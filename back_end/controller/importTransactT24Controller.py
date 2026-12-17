import re

from fastapi import HTTPException, UploadFile

from service import ImportTransactT24Service


class ImportTransactT24Controller:
    def __init__(self):
        self.service = ImportTransactT24Service()
        self.pattern = re.compile(r"^t24_(\d{8})\.csv$|^transact_t24_(\d{8})\.csv$")

    def validate_filename(self, filename: str):
        match = self.pattern.match(filename)
        if not match:
            return None
        return next((value for value in match.groups() if value), None)

    def process_file(self, file: UploadFile, import_date: str):
        try:
            rows_inserted, insert_errors = self.service.process_file(file, import_date)

            if rows_inserted == 0:
                errors = insert_errors or ["Le fichier est vide ou illisible"]
                return {
                    "filename": file.filename,
                    "success": False,
                    "messages": errors,
                    "rows_inserted": 0,
                    "error_count": len(errors),
                }

            messages = [
                f"Import réussi : {file.filename} "
                f"({rows_inserted} transactions importées)"
            ]
            messages.extend(insert_errors)

            return {
                "filename": file.filename,
                "success": True,
                "messages": messages,
                "rows_inserted": rows_inserted,
                "error_count": len(insert_errors),
            }

        except HTTPException:
            raise
        except Exception as error:
            message = f"Erreur import {file.filename} : {error}"
            return {
                "filename": file.filename,
                "success": False,
                "messages": [message],
                "rows_inserted": 0,
                "error_count": 1,
            }
