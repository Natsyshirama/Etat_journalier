import re
from datetime import datetime, timedelta
from sqlalchemy import text
from db.db import DB

class PowerCardController:
    def __init__(self):
        self.db = DB()

        

    def get_transact_by_reference(self, reference: str):
        if not reference or not str(reference).strip():
            return {"success": False, "error": "Reference vide", "data": []}

        ref = str(reference).strip()

        conn = None
        try:
            query = text("""
                SELECT
                    id,
                    external_stan,
                    reference,
                    source,
                    destination,
                    message,
                    processing_code,
                    action,
                    pan,
                    DATE_FORMAT(local_time, '%Y-%m-%d %H:%i:%s') AS local_time,
                    DATE_FORMAT(internal_time, '%Y-%m-%d %H:%i:%s') AS internal_time,
                    transaction_amount,
                    terminal_no,
                    acceptor_point,
                    authorization_reference,
                    current_table_indicator,
                    source_account_number,
                    DATE_FORMAT(import_date, '%Y-%m-%d') AS import_date,
                    DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') AS created_at
                FROM transact_power_card
                WHERE reference = :reference
                ORDER BY local_time DESC
            """)

            conn = self.db.connect()
            result = conn.execute(query, {"reference": ref})

            rows = [dict(zip(result.keys(), row)) for row in result.fetchall()]

            return {
                "success": True,
                "data": rows,
                "count": len(rows)
            }

        except Exception as e:
            print(f"[ERREUR] Impossible de récupérer la transaction Power Card par référence : {e}")
            return {
                "success": False,
                "error": str(e),
                "data": []
            }
        finally:
            if conn:
                conn.close()


    def get_transactions_by_date(self, start_date: str, end_date: str = None, limit: int = 100, offset: int = 0):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", start_date):
            return {"success": False, "error": "Format date début invalide, utilisez YYYY-MM-DD", "data": []}

        if end_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", end_date):
            return {"success": False, "error": "Format date fin invalide, utilisez YYYY-MM-DD", "data": []}

        conn = None
        try:
            if end_date:
                query = text("""
                    SELECT
                        id,
                        external_stan,
                        reference,
                        source,
                        destination,
                        message,
                        processing_code,
                        action,
                        pan,
                        DATE_FORMAT(local_time, '%Y-%m-%d %H:%i:%s') AS local_time,
                        DATE_FORMAT(internal_time, '%Y-%m-%d %H:%i:%s') AS internal_time,
                        transaction_amount,
                        terminal_no,
                        acceptor_point,
                        authorization_reference,
                        current_table_indicator,
                        source_account_number,
                        DATE_FORMAT(import_date, '%Y-%m-%d') AS import_date,
                        DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') AS created_at
                    FROM transact_power_card
                    WHERE DATE(local_time) BETWEEN :start_date AND :end_date
                    ORDER BY local_time DESC
                    LIMIT :limit
                    OFFSET :offset
                """)
                params = {"start_date": start_date, "end_date": end_date, "limit": limit, "offset": offset}
            else:
                query = text("""
                    SELECT
                        id,
                        external_stan,
                        reference,
                        source,
                        destination,
                        message,
                        processing_code,
                        action,
                        pan,
                        DATE_FORMAT(local_time, '%Y-%m-%d %H:%i:%s') AS local_time,
                        DATE_FORMAT(internal_time, '%Y-%m-%d %H:%i:%s') AS internal_time,
                        transaction_amount,
                        terminal_no,
                        acceptor_point,
                        authorization_reference,
                        current_table_indicator,
                        source_account_number,
                        DATE_FORMAT(import_date, '%Y-%m-%d') AS import_date,
                        DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') AS created_at
                    FROM transact_power_card
                    WHERE DATE(local_time) = :start_date
                    ORDER BY local_time DESC
                    LIMIT :limit
                    OFFSET :offset
                """)
                params = {"start_date": start_date, "limit": limit, "offset": offset}

            conn = self.db.connect()
            result = conn.execute(query, params)
            columns = result.keys()
            data = [dict(zip(columns, row)) for row in result.fetchall()]

            return {"success": True, "data": data, "count": len(data)}

        except Exception as e:
            print(f"[ERREUR] Impossible de récupérer les transactions Power Card : {e}")
            return {"success": False, "error": str(e), "data": []}

        finally:
            if conn:
                try:
                    conn.close()
                except Exception as close_err:
                    print(f"[ERREUR] Fermeture connexion: {close_err}")
    
    _AMOUNT_EXPR = """
        CAST(
            REPLACE(REPLACE(transaction_amount, ',', ''), ' MGA', '')
            AS DECIMAL(18,2)
        )
    """
    def get_power_card_stats(self, import_date: str = None, month: str = None):
        conn = None

        try:
            conn = self.db.connect()

            if import_date:
                return self._get_stats_for_date(conn, import_date)
            if month:
                month_start = datetime.strptime(month, "%Y-%m")
                next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
                return self._get_stats_for_period(
                    conn,
                    "local_time >= :period_start AND local_time < :period_end",
                    {"period_start": month_start, "period_end": next_month}
                )
            else:
                return self._get_stats_all_dates(conn)

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

        finally:
            if conn:
                conn.close()

    def _get_stats_for_date(self, conn, local_date):
        return self._get_stats_for_period(
            conn,
            "DATE(local_time) = :local_date",
            {"local_date": local_date}
        )

    def _get_stats_for_period(self, conn, period_filter, params):
        global_query = text(f"""
            SELECT
                COUNT(*) AS withdrawal_total_transactions,
                SUM({self._AMOUNT_EXPR}) AS withdrawal_total_amount
            FROM transact_power_card
            WHERE processing_code='WITHDRAWAL'
            AND {period_filter}
        """)

        stats = dict(conn.execute(global_query, params).mappings().first() or {})

        action_query = text(f"""
            SELECT
                action,
                COUNT(*) AS count,
                SUM({self._AMOUNT_EXPR}) AS amount
            FROM transact_power_card
            WHERE processing_code='WITHDRAWAL'
            AND {period_filter}
            AND action IN (
                'Approved',
                'non approuved',
                'Canceled',
                'Exceeds withdrawal limit',
                'Issuer not available',
                'No sufficient funds',
                'Rejected',
                'Reversal accepted'
            )
            GROUP BY action
            ORDER BY count DESC
        """)

        stats["actions"] = [dict(r) for r in conn.execute(action_query, params).mappings().all()]

        return {
            "success": True,
            "data": stats
        }

    def _get_stats_all_dates(self, conn):
        
        global_query = text(f"""
            SELECT
                COUNT(*) AS withdrawal_total_transactions,
                SUM({self._AMOUNT_EXPR}) AS withdrawal_total_amount
            FROM transact_power_card
            WHERE processing_code='WITHDRAWAL'
        """)

        stats = dict(conn.execute(global_query).mappings().first() or {})

        action_query = text(f"""
            SELECT
                action,
                COUNT(*) AS count,
                SUM({self._AMOUNT_EXPR}) AS amount
            FROM transact_power_card
            WHERE processing_code='WITHDRAWAL'
                AND action IN (
                'Approved',
                'non approuved',
                'Canceled',
                'Exceeds withdrawal limit',
                'Issuer not available',
                'No sufficient funds',
                'Rejected',
                'Reversal accepted'
                )
            GROUP BY action
            ORDER BY count DESC
        """)

        stats["actions"] = [dict(r) for r in conn.execute(action_query).mappings().all()]

        return {
            "success": True,
            "data": stats
        }

    def _get_terminal_stats(self, conn, local_date=None, month=None):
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

        query = text(f"""
            SELECT
                COALESCE(terminal_no, 'INCONNU') AS terminal_no,
                action,
                COUNT(*) AS transaction_count,
                COALESCE(SUM({self._AMOUNT_EXPR}), 0) AS total_amount
            FROM transact_power_card
            WHERE processing_code = 'WITHDRAWAL'
            {date_filter}
            GROUP BY terminal_no, action
            ORDER BY terminal_no, transaction_count DESC
        """)

        rows = conn.execute(query, params).mappings().all()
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
                    "other_actions": {}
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
                stats["other_actions"][action] = (
                    stats["other_actions"].get(action, 0) + count
                )

        result = []

        for stats in terminals.values():
            total = stats["total_transactions"]

            stats["success_rate"] = round(
                (stats["approved_count"] / total) * 100,
                2
            ) if total else 0

            result.append(stats)

        return result

    def get_stats_by_terminal_all_date(self, month=None):
        conn = None

        try:
            conn = self.db.connect()
            data = self._get_terminal_stats(conn, month=month)

            return {
                "success": True,
                "data": data,
                "count": len(data)
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": []
            }

        finally:
            if conn:
                conn.close()

    def get_stats_by_terminal_for_date(self, date):
        conn = None

        try:
            conn = self.db.connect()
            data = self._get_terminal_stats(conn, date)

            return {
                "success": True,
                "data": data,
                "count": len(data)
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": []
            }

        finally:
            if conn:
                conn.close()
