import io
import math
from datetime import datetime

import pandas as pd
from fastapi import UploadFile
from sqlalchemy import text

from db.db import DB
from service.upload_limits import MAX_CSV_ROWS, ensure_csv_row_limit, read_csv_upload


class ImportPowerCardService:
    def __init__(self):
        self.db = DB()

    def init_table(self):
        conn = self.db.connect()
        try:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS transact_power_card (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    external_stan VARCHAR(50),
                    reference VARCHAR(100),
                    source VARCHAR(100),
                    destination VARCHAR(100),
                    message VARCHAR(255),
                    processing_code VARCHAR(50),
                    action VARCHAR(50),
                    pan VARCHAR(100),
                    local_time DATETIME,
                    internal_time DATETIME,
                    transaction_amount VARCHAR(50),
                    terminal_no VARCHAR(50),
                    acceptor_point VARCHAR(50),
                    authorization_reference VARCHAR(100),
                    current_table_indicator VARCHAR(50),
                    source_account_number VARCHAR(100),
                    import_date DATE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_import_date (import_date),
                    INDEX idx_reference (reference),
                    INDEX idx_pan (pan)
                )
            """))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_last_local_time(self):
        conn = self.db.connect()
        try:
            result = conn.execute(text("""
                SELECT DATE_FORMAT(MAX(local_time), '%Y-%m-%d %H:%i:%s') AS local_time
                FROM transact_power_card
            """)).mappings().first()
            return result["local_time"] if result else None
        finally:
            conn.close()

    def normalize_csv_content(self, content: str) -> str:
        lines = []
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith('"') and line.endswith('"'):
                line = line[1:-1]
            lines.append(line.replace('""', '"'))
        return "\n".join(lines)

    def clean_cell(self, value):
        if value is None or pd.isna(value) or value == "":
            return None

        value = str(value).strip()
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        if value.startswith("="):
            value = value[1:].replace('"', '')

        value = value.strip()
        if not value or value.lower() in ("nan", "null", "none"):
            return None
        return value

    def read_csv_file(self, file: UploadFile):
        content = read_csv_upload(file)
        content = self.normalize_csv_content(content)

        df = pd.read_csv(
            io.StringIO(content),
            sep=",",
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
            str(column).strip()
            .replace('"', '')
            .lower()
            .replace(" ", "_")
            .replace(".", "")
            .replace("é", "e")
            .replace("è", "e")
            .replace("à", "a")
            .replace("ô", "o")
            .replace("î", "i")
            for column in df.columns
        ]

        for column in df.columns:
            df[column] = df[column].apply(self.clean_cell)

        return df

    def convert_datetime(self, date_str):
        if not date_str or date_str in ("None", "null", ""):
            return None

        for date_format in ("%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M"):
            try:
                return datetime.strptime(date_str, date_format).strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
        return None

    def clean_params(self, params):
        cleaned = {}
        for key, value in params.items():
            if value is None:
                cleaned[key] = None
                continue

            try:
                if pd.isna(value):
                    cleaned[key] = None
                    continue
            except (TypeError, ValueError):
                pass

            if isinstance(value, float) and math.isnan(value):
                cleaned[key] = None
                continue

            if isinstance(value, str):
                value = value.strip()
                if not value or value.lower() in ("nan", "none", "null"):
                    cleaned[key] = None
                    continue

            cleaned[key] = value
        return cleaned

    def insert_data(self, conn, df: pd.DataFrame, import_date: str):
        rows_inserted = 0
        errors = []

        insert_sql = text("""
            INSERT INTO transact_power_card (
                external_stan, reference, source, destination, message,
                processing_code, action, pan, local_time, internal_time,
                transaction_amount, terminal_no, acceptor_point,
                authorization_reference, current_table_indicator,
                source_account_number, import_date
            )
            VALUES (
                :external_stan, :reference, :source, :destination, :message,
                :processing_code, :action, :pan, :local_time, :internal_time,
                :transaction_amount, :terminal_no, :acceptor_point,
                :authorization_reference, :current_table_indicator,
                :source_account_number, :import_date
            )
        """)

        for index, row in df.iterrows():
            params = self.clean_params({
                "external_stan": row.get("external_stan"),
                "reference": row.get("reference"),
                "source": row.get("source"),
                "destination": row.get("destination"),
                "message": row.get("message"),
                "processing_code": row.get("processing_code"),
                "action": row.get("action"),
                "pan": row.get("pan"),
                "local_time": self.convert_datetime(row.get("local_time")),
                "internal_time": self.convert_datetime(row.get("internal_time")),
                "transaction_amount": row.get("transaction_amount"),
                "terminal_no": row.get("terminal_no"),
                "acceptor_point": row.get("acceptor_point"),
                "authorization_reference": row.get("authorization_reference"),
                "current_table_indicator": row.get("current_table_indicator"),
                "source_account_number": row.get("source_account_number"),
                "import_date": import_date,
            })

            try:
                conn.execute(insert_sql, params)
                rows_inserted += 1
            except Exception as error:
                errors.append(f"Ligne {index + 2}: {error}")

        return rows_inserted, errors

    def process_file(self, file: UploadFile, import_date: str):
        df = self.read_csv_file(file)
        if df.empty:
            return 0, ["Le fichier est vide"]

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
