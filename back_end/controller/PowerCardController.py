from service import PowerCardService


class PowerCardController:
    def __init__(self):
        self.service = PowerCardService()

    def get_transact_by_reference(self, reference: str):
        return self.service.get_transact_by_reference(reference)

    def get_transactions_by_date(self, start_date: str, end_date: str = None, limit: int = 100, offset: int = 0):
        return self.service.get_transactions_by_date(start_date, end_date, limit, offset)

    def get_power_card_stats(self, import_date: str = None, month: str = None):
        return self.service.get_power_card_stats(import_date, month)

    def get_stats_by_terminal_all_date(self, month=None):
        return self.service.get_terminal_stats(month=month)

    def get_stats_by_terminal_for_date(self, date):
        return self.service.get_terminal_stats(local_date=date)
