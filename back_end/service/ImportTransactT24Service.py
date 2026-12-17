import io
import math
import re
from datetime import datetime

import pandas as pd
from fastapi import UploadFile
from sqlalchemy import text

from db.db import DB
from service.upload_limits import MAX_CSV_ROWS, ensure_csv_row_limit, read_csv_upload


class ImportTransactT24Service:
    def __init__(self):
        self.db = DB()

    def init_table(self):
        conn = self.db.connect()
        try:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS transact_t24 (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    account_number VARCHAR(100),
                    credit_amount VARCHAR(50),
                    processing_date DATE,
                    pan VARCHAR(100),
                    rrn VARCHAR(100),
                    compte_db_cions VARCHAR(100),
                    saisie_le VARCHAR(100),
                    import_date DATE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_processing_date (processing_date),
                    INDEX idx_account_number (account_number)
                )
            """))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def clean_cell(self, value):
        if value is None:
            return None

        try:
            if pd.isna(value):
                return None
        except (TypeError, ValueError):
            pass

        value = str(value).strip()
        if not value or value.lower() in ("nan", "none", "null"):
            return None
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        if value.startswith("="):
            value = value[1:]
        return value.replace('"', '')

    def read_csv_file(self, file: UploadFile):
        content = read_csv_upload(file)

        df = pd.read_csv(
            io.StringIO(content),
            sep=None,
            engine="python",
            quotechar='"',
            dtype=str,
            keep_default_na=False,
            na_values=[""],
            skipinitialspace=True,
            nrows=MAX_CSV_ROWS + 1,
        )

        ensure_csv_row_limit(len(df))
        if df.empty:
            return pd.DataFrame()

        df.columns = [
            str(column)
            .replace("\ufeff", "")
            .strip()
            .replace('"', '')
            .lower()
            .replace(" ", "_")
            .replace(".", "_")
            for column in df.columns
        ]

        for column in df.columns:
            df[column] = df[column].apply(self.clean_cell)

        return df

    def convert_processing_date(self, value):
        if not value:
            return None

        value = str(value).strip()
        if re.fullmatch(r"\d{8}", value):
            try:
                return datetime.strptime(value, "%Y%m%d").strftime("%Y-%m-%d")
            except ValueError:
                return None

        for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(value, date_format).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return None

    def sanitize_value(self, value):
        if value is None:
            return None

        try:
            if pd.isna(value):
                return None
        except (TypeError, ValueError):
            pass

        if isinstance(value, float) and math.isnan(value):
            return None

        value = str(value).strip()
        if not value or value.lower() in ("nan", "none", "null"):
            return None
        return value

    def get_value(self, row, *names):
        for name in names:
            value = row.get(name)
            if value is not None and str(value).strip() != "":
                return value
        return None

    def insert_data(self, conn, df: pd.DataFrame, import_date: str):
        rows_inserted = 0
        errors = []

        insert_sql = text("""
            INSERT INTO transact_t24 (
                account_number, credit_amount, processing_date,
                pan, rrn, compte_db_cions, saisie_le, import_date
            ) VALUES (
                :account_number, :credit_amount, :processing_date,
                :pan, :rrn, :compte_db_cions, :saisie_le, :import_date
            )
        """)

        for index, row in df.iterrows():
            params = {
                "account_number": self.sanitize_value(self.get_value(
                    row, "creditaccountnumber", "num_compte_credit", "num_compte"
                )),
                "credit_amount": self.sanitize_value(self.get_value(
                    row, "creditamount", "credit_amount"
                )),
                "processing_date": self.convert_processing_date(self.get_value(
                    row, "processingdate", "processing_date"
                )),
                "pan": self.sanitize_value(self.get_value(
                    row, "l_at_pan_no", "latpanno"
                )),
                "rrn": self.sanitize_value(self.get_value(
                    row, "l_at_rrn", "latrrn"
                )),
                "compte_db_cions": self.sanitize_value(self.get_value(
                    row, "compte_db_cions", "chargesacctno"
                )),
                "saisie_le": self.sanitize_value(self.get_value(
                    row, "saisi_le", "datetime"
                )),
                "import_date": import_date,
            }

            try:
                conn.execute(insert_sql, params)
                rows_inserted += 1
            except Exception as error:
                errors.append(f"Ligne {index + 2}: {error}")

        return rows_inserted, errors

    def process_file(self, file: UploadFile, import_date: str):
        df = self.read_csv_file(file)
        if df.empty:
            return 0, ["Le fichier est vide ou illisible"]

        conn = self.db.connect()
        try:
            self.init_table()
            rows_inserted, insert_errors = self.insert_data(conn, df, import_date)
            conn.commit()
            return rows_inserted, insert_errors
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
