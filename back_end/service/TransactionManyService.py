import re
from datetime import datetime, timedelta

from sqlalchemy import text

from controller.transactionController import TransactionController
from db.db import DB


class TransactionManyService:
    def __init__(self):
        self.db = DB()

    def parse_saisie_le(self, value):
        if not value:
            return None
        value = str(value).strip()
        if not re.fullmatch(r"\d{10,}", value):
            return None
        value = value[:10]
        try:
            year = 2000 + int(value[0:2])
            month = int(value[2:4])
            day = int(value[4:6])
            hour = int(value[6:8])
            minute = int(value[8:10])
            return datetime(year, month, day, hour, minute)
        except (ValueError, TypeError):
            return None

    def get_transact_by_saisie_many(self, start_yyyymmdd: str, end_yyyymmdd: str):
        if not re.fullmatch(r"\d{8}", start_yyyymmdd) or not re.fullmatch(r"\d{8}", end_yyyymmdd):
            return {"success": False, "error": "Format date invalide, utilisez YYYYMMDD", "data": []}

        start_date = datetime.strptime(start_yyyymmdd, "%Y%m%d").strftime("%Y-%m-%d")
        end_date = datetime.strptime(end_yyyymmdd, "%Y%m%d").strftime("%Y-%m-%d")
        conn = self.db.connect()
        try:
            rows = conn.execute(text("""
                SELECT processing_date, saisie_le
                FROM transact_t24
                WHERE processing_date BETWEEN :start_date AND :end_date
                ORDER BY processing_date ASC, saisie_le ASC
            """), {"start_date": start_date, "end_date": end_date}).mappings().all()

            groups = {}
            for row in rows:
                processing_date = row.get("processing_date")
                if not processing_date:
                    continue
                if isinstance(processing_date, datetime):
                    processing_date = processing_date.strftime("%Y-%m-%d")
                else:
                    processing_date = str(processing_date).strip()

                parsed = self.parse_saisie_le(row.get("saisie_le"))
                if parsed is None:
                    continue

                date_time = parsed.strftime("%Y-%m-%d %H:%M:%S")
                item = groups.setdefault(processing_date, {
                    "processing_date": processing_date,
                    "count": 0,
                    "start_datetime": None,
                    "end_datetime": None,
                })
                item["count"] += 1
                if item["start_datetime"] is None or date_time < item["start_datetime"]:
                    item["start_datetime"] = date_time
                if item["end_datetime"] is None or date_time > item["end_datetime"]:
                    item["end_datetime"] = date_time

            data = list(groups.values())
            return {"success": True, "data": data, "count": len(groups)}
        except Exception as error:
            return {"success": False, "error": str(error), "data": []}
        finally:
            conn.close()

    def ensure_powercard_processing_date_column(self, conn):
        exists = conn.execute(
            text("SHOW COLUMNS FROM transact_power_card LIKE 'processing_date'")
        ).fetchone()
        if not exists:
            conn.execute(text("ALTER TABLE transact_power_card ADD COLUMN processing_date DATE"))

    def insert_processing_date_to_power_many(self, start_yyyymmdd: str, end_yyyymmdd: str):
        result = self.get_transact_by_saisie_many(start_yyyymmdd, end_yyyymmdd)
        if not result.get("success", False):
            return result

        periods = result.get("data", [])
        if not periods:
            return {"success": True, "message": "Aucune période T24 trouvée", "processed": []}

        conn = self.db.connect()
        processed = []
        previous_end = None
        try:
            self.ensure_powercard_processing_date_column(conn)
            for period in periods:
                processing_date = period["processing_date"]
                start_dt = period["start_datetime"]
                end_dt = period["end_datetime"]
                if not start_dt or not end_dt:
                    continue

                end_dt_plus = (
                    datetime.strptime(end_dt, "%Y-%m-%d %H:%M:%S") + timedelta(seconds=59)
                ).strftime("%Y-%m-%d %H:%M:%S")

                count_row = conn.execute(text("""
                    SELECT COUNT(*) AS cnt
                    FROM transact_power_card
                    WHERE local_time BETWEEN :start_dt AND :end_dt
                """), {"start_dt": start_dt, "end_dt": end_dt}).fetchone()
                total_in_range = int(count_row[0] or 0) if count_row else 0

                exact_result = conn.execute(text("""
                    UPDATE transact_power_card
                    SET processing_date = :processing_date
                    WHERE local_time BETWEEN :start_dt AND :end_dt_plus
                      AND processing_date IS NULL
                """), {
                    "processing_date": processing_date,
                    "start_dt": start_dt,
                    "end_dt_plus": end_dt_plus,
                })
                exact_count = exact_result.rowcount

                auto_count = 0
                if previous_end is not None:
                    auto_result = conn.execute(text("""
                        UPDATE transact_power_card
                        SET processing_date = :processing_date
                        WHERE local_time > :previous_end
                          AND local_time <= :end_dt_plus
                          AND processing_date IS NULL
                    """), {
                        "processing_date": processing_date,
                        "previous_end": previous_end,
                        "end_dt_plus": end_dt_plus,
                    })
                    auto_count = auto_result.rowcount

                warning = None
                if total_in_range == 0:
                    warning = f"Aucune transaction PowerCard trouvée entre {start_dt} et {end_dt}"

                processed.append({
                    "processing_date": processing_date,
                    "start_datetime": start_dt,
                    "end_datetime": end_dt_plus,
                    "rows_in_range": total_in_range,
                    "warning": warning,
                    "exact_updated_rows": exact_count,
                    "auto_updated_rows": auto_count,
                    "total_updated_rows": exact_count + auto_count,
                })
                previous_end = end_dt_plus

            conn.commit()
            return {"success": True, "processed": processed}
        except Exception as error:
            conn.rollback()
            return {"success": False, "error": str(error), "processed": []}
        finally:
            conn.close()

    def get_diff_many(self, start_yyyymmdd: str, end_yyyymmdd: str):
        periods = self.get_liste_processing_date(start_yyyymmdd, end_yyyymmdd)
        if not periods.get("success", False):
            return {"success": False, "error": periods.get("error", "Erreur obtention périodes"), "periods": []}

        data = periods.get("data", [])
        if not data:
            return {"success": True, "periods": [], "message": "Aucune période T24 trouvée pour cet intervalle"}

        transaction_controller = TransactionController()
        output = []
        for period in data:
            processing_date = period.get("processing_date")
            if not processing_date:
                continue
            diff_result = transaction_controller.get_diff(processing_date)
            output.append({
                "processing_date": processing_date,
                "t24_period": {
                    "start_datetime": period.get("start_datetime"),
                    "end_datetime": period.get("end_datetime"),
                    "count": period.get("count"),
                },
                "diff": diff_result,
            })

        return {"success": True, "periods": output}

    def get_liste_processing_date(self, start_yyyymmdd: str, end_yyyymmdd: str):
        return self.get_transact_by_saisie_many(start_yyyymmdd, end_yyyymmdd)
