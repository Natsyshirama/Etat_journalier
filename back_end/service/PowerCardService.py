import re
from datetime import datetime, timedelta

from sqlalchemy import text

from db.db import DB


class PowerCardService:
    AMOUNT_EXPR = """
        CAST(REPLACE(REPLACE(transaction_amount, ',', ''), ' MGA', '') AS DECIMAL(18,2))
    """

    def __init__(self):
        self.db = DB()

    def get_transact_by_reference(self, reference: str):
        if not reference or not str(reference).strip():
            return {"success": False, "error": "Reference vide", "data": []}

        conn = self.db.connect()
        try:
            result = conn.execute(text("""
                SELECT id, external_stan, reference, source, destination, message,
                       processing_code, action, pan,
                       DATE_FORMAT(local_time, '%Y-%m-%d %H:%i:%s') AS local_time,
                       DATE_FORMAT(internal_time, '%Y-%m-%d %H:%i:%s') AS internal_time,
                       transaction_amount, terminal_no, acceptor_point,
                       authorization_reference, current_table_indicator,
                       source_account_number,
                       DATE_FORMAT(import_date, '%Y-%m-%d') AS import_date,
                       DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') AS created_at
                FROM transact_power_card
                WHERE reference = :reference
                ORDER BY local_time DESC
            """), {"reference": str(reference).strip()})
            rows = [dict(row) for row in result.mappings().all()]
            return {"success": True, "data": rows, "count": len(rows)}
        except Exception as error:
            return {"success": False, "error": str(error), "data": []}
        finally:
            conn.close()

    def get_transactions_by_date(self, start_date: str, end_date: str = None, limit: int = 100, offset: int = 0):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", start_date):
            return {"success": False, "error": "Format date début invalide, utilisez YYYY-MM-DD", "data": []}
        if end_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", end_date):
            return {"success": False, "error": "Format date fin invalide, utilisez YYYY-MM-DD", "data": []}

        conn = self.db.connect()
        try:
            if end_date:
                query = text("""
                    SELECT id, external_stan, reference, source, destination, message,
                           processing_code, action, pan,
                           DATE_FORMAT(local_time, '%Y-%m-%d %H:%i:%s') AS local_time,
                           DATE_FORMAT(internal_time, '%Y-%m-%d %H:%i:%s') AS internal_time,
                           transaction_amount, terminal_no, acceptor_point,
                           authorization_reference, current_table_indicator,
                           source_account_number,
                           DATE_FORMAT(import_date, '%Y-%m-%d') AS import_date,
                           DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') AS created_at
                    FROM transact_power_card
                    WHERE DATE(local_time) BETWEEN :start_date AND :end_date
                    ORDER BY local_time DESC
                    LIMIT :limit OFFSET :offset
                """)
                params = {"start_date": start_date, "end_date": end_date, "limit": limit, "offset": offset}
            else:
                query = text("""
                    SELECT id, external_stan, reference, source, destination, message,
                           processing_code, action, pan,
                           DATE_FORMAT(local_time, '%Y-%m-%d %H:%i:%s') AS local_time,
                           DATE_FORMAT(internal_time, '%Y-%m-%d %H:%i:%s') AS internal_time,
                           transaction_amount, terminal_no, acceptor_point,
                           authorization_reference, current_table_indicator,
                           source_account_number,
                           DATE_FORMAT(import_date, '%Y-%m-%d') AS import_date,
                           DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') AS created_at
                    FROM transact_power_card
                    WHERE DATE(local_time) = :start_date
                    ORDER BY local_time DESC
                    LIMIT :limit OFFSET :offset
                """)
                params = {"start_date": start_date, "limit": limit, "offset": offset}

            rows = conn.execute(query, params).mappings().all()
            data = [dict(row) for row in rows]
            return {"success": True, "data": data, "count": len(data)}
        except Exception as error:
            return {"success": False, "error": str(error), "data": []}
        finally:
            conn.close()

    def get_power_card_stats(self, import_date: str = None, month: str = None):
        conn = self.db.connect()
        try:
            params = {}
            period_filter = None
            if import_date:
                period_filter = "DATE(local_time) = :local_date"
                params["local_date"] = import_date
            elif month:
                month_start = datetime.strptime(month, "%Y-%m")
                next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
                period_filter = "local_time >= :period_start AND local_time < :period_end"
                params.update({"period_start": month_start, "period_end": next_month})

            if period_filter:
                global_query = text(f"""
                    SELECT COUNT(*) AS withdrawal_total_transactions,
                           SUM({self.AMOUNT_EXPR}) AS withdrawal_total_amount
                    FROM transact_power_card
                    WHERE processing_code='WITHDRAWAL' AND {period_filter}
                """)
                action_query = text(f"""
                    SELECT action, COUNT(*) AS count, SUM({self.AMOUNT_EXPR}) AS amount
                    FROM transact_power_card
                    WHERE processing_code='WITHDRAWAL' AND {period_filter}
                      AND action IN ('Approved','non approuved','Canceled','Exceeds withdrawal limit','Issuer not available','No sufficient funds','Rejected','Reversal accepted')
                    GROUP BY action
                    ORDER BY count DESC
                """)
            else:
                global_query = text(f"""
                    SELECT COUNT(*) AS withdrawal_total_transactions,
                           SUM({self.AMOUNT_EXPR}) AS withdrawal_total_amount
                    FROM transact_power_card
                    WHERE processing_code='WITHDRAWAL'
                """)
                action_query = text(f"""
                    SELECT action, COUNT(*) AS count, SUM({self.AMOUNT_EXPR}) AS amount
                    FROM transact_power_card
                    WHERE processing_code='WITHDRAWAL'
                      AND action IN ('Approved','non approuved','Canceled','Exceeds withdrawal limit','Issuer not available','No sufficient funds','Rejected','Reversal accepted')
                    GROUP BY action
                    ORDER BY count DESC
                """)

            stats = dict(conn.execute(global_query, params).mappings().first() or {})
            stats["actions"] = [dict(row) for row in conn.execute(action_query, params).mappings().all()]
            return {"success": True, "data": stats}
        except Exception as error:
            return {"success": False, "error": str(error)}
        finally:
            conn.close()

    def get_terminal_stats(self, local_date=None, month=None):
        conn = self.db.connect()
        try:
            date_filter = ""
            params = {}
            if local_date:
                date_filter = "AND DATE(local_time) = :local_date"
                params["local_date"] = local_date
            elif month:
                month_start = datetime.strptime(month, "%Y-%m")
                next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
                date_filter = "AND local_time >= :period_start AND local_time < :period_end"
                params.update({"period_start": month_start, "period_end": next_month})

            rows = conn.execute(text(f"""
                SELECT COALESCE(terminal_no, 'INCONNU') AS terminal_no,
                       action, COUNT(*) AS transaction_count,
                       COALESCE(SUM({self.AMOUNT_EXPR}), 0) AS total_amount
                FROM transact_power_card
                WHERE processing_code='WITHDRAWAL' {date_filter}
                GROUP BY terminal_no, action
                ORDER BY terminal_no, transaction_count DESC
            """), params).mappings().all()

            terminals = {}
            for row in rows:
                terminal = row["terminal_no"]
                action = (row["action"] or "AUTRE").strip()
                action_key = action.lower()
                count = int(row["transaction_count"] or 0)
                amount = float(row["total_amount"] or 0)

                if terminal not in terminals:
                    terminals[terminal] = {
                        "terminal_no": terminal,
                        "total_transactions": 0,
                        "approved_count": 0,
                        "canceled_count": 0,
                        "other_count": 0,
                        "approved_amount": 0,
                        "success_rate": 0,
                        "other_actions": {},
                    }

                stats = terminals[terminal]
                stats["total_transactions"] += count
                if action_key == "approved":
                    stats["approved_count"] += count
                    stats["approved_amount"] += amount
                elif action_key == "canceled":
                    stats["canceled_count"] += count
                else:
                    stats["other_count"] += count
                    stats["other_actions"][action] = stats["other_actions"].get(action, 0) + count

            data = list(terminals.values())
            for stats in data:
                total = stats["total_transactions"]
                stats["success_rate"] = round(stats["approved_count"] / total * 100, 2) if total else 0

            return {"success": True, "data": data, "count": len(data)}
        except Exception as error:
            return {"success": False, "error": str(error), "data": []}
        finally:
            conn.close()
