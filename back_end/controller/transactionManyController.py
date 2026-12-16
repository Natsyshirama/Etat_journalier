from service import TransactionManyService


class TransactionManyController:
    def __init__(self):
        self.service = TransactionManyService()

    def get_transact_by_saisie_many(self, start_yyyymmdd: str, end_yyyymmdd: str):
        return self.service.get_transact_by_saisie_many(start_yyyymmdd, end_yyyymmdd)

    def insert_processing_date_to_power_many(self, start_yyyymmdd: str, end_yyyymmdd: str):
        return self.service.insert_processing_date_to_power_many(start_yyyymmdd, end_yyyymmdd)

    def get_liste_processing_date(self, start_yyyymmdd: str, end_yyyymmdd: str):
        return self.service.get_liste_processing_date(start_yyyymmdd, end_yyyymmdd)

    def get_diff_many(self, start_yyyymmdd: str, end_yyyymmdd: str):
        return self.service.get_diff_many(start_yyyymmdd, end_yyyymmdd)
