import re

from fastapi import HTTPException, UploadFile

from service import ImportPowerCardService


class ImportPowerCardController:
    def __init__(self):
        self.service = ImportPowerCardService()
        self.pattern = re.compile(r"^powercard_(\d{8})\.csv$")

    def validate_filename(self, filename: str):
        match = self.pattern.match(filename)
        if not match:
            raise ValueError(
                "Nom de fichier invalide. Format attendu: "
                f"powercard_YYYYMMDD.csv. Reçu: {filename}"
            )
        return match.group(1)

    def get_last_local_time(self):
        try:
            local_time = self.service.get_last_local_time()
            return {"success": True, "data": local_time}
        except Exception as error:
            return {"success": False, "error": str(error), "data": None}

    def process_file(self, file: UploadFile, import_date: str):
        errors = []
        success = []

        try:
            self.validate_filename(file.filename)
            rows_inserted, insert_errors = self.service.process_file(file, import_date)

            if rows_inserted == 0:
                errors.extend(insert_errors)
                return {
                    "filename": file.filename,
                    "success": False,
                    "messages": errors,
                    "rows_inserted": 0,
                    "error_count": len(errors),
                }

            success.append(
                f"Import réussi : {file.filename} "
                f"({rows_inserted} transactions importées)"
            )
            if insert_errors:
                errors.extend(insert_errors)

            return {
                "filename": file.filename,
                "success": True,
                "messages": success + errors,
                "rows_inserted": rows_inserted,
                "error_count": len(errors),
            }

        except HTTPException:
            raise
        except ValueError as error:
            errors.append(str(error))
        except Exception as error:
            errors.append(f"Erreur import {file.filename} : {error}")

        return {
            "filename": file.filename,
            "success": False,
            "messages": errors,
            "rows_inserted": 0,
            "error_count": len(errors),
        }
