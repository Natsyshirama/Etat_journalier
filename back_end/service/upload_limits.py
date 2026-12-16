from fastapi import HTTPException, UploadFile


MAX_CSV_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_CSV_ROWS = 75_000


def read_csv_upload(file: UploadFile) -> str:
    try:
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=400, detail="Impossible de lire le fichier uploadé") from error

    if size > MAX_CSV_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier dépasse la limite de {MAX_CSV_UPLOAD_BYTES // (1024 * 1024)} MiB",
        )

    content = file.file.read(MAX_CSV_UPLOAD_BYTES + 1)
    if len(content) > MAX_CSV_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier dépasse la limite de {MAX_CSV_UPLOAD_BYTES // (1024 * 1024)} MiB",
        )

    return content.decode("utf-8", errors="replace")


def ensure_csv_row_limit(row_count: int):
    if row_count > MAX_CSV_ROWS:
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier dépasse la limite de {MAX_CSV_ROWS} lignes",
        )