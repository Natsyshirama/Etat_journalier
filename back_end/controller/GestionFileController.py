from service import GestionFileService


class GestionFileController:
    def __init__(self):
        self.service = GestionFileService()

    def deleteByimportDate(self, source: str, date: str):
        return self.service.delete_by_import_date(source, date)

    def getTransactByImportDateT24(self):
        return self.service.get_import_dates_t24()

    def getTransactByImportDatePc(self):
        return self.service.get_import_dates_powercard()
