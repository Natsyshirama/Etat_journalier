from sqlalchemy import text

from db.db import DB


ZONES = (
    "NORD",
    "SUD",
    "EST",
    "TANA CENTRE",
    "TANA AVARADRANO",
    "TANA ATSIMONDRANO",
)

AGENCES = (
    ("MG0010002", "A02", "Analamahintsy", "TANA CENTRE"),
    ("MG0010003", "A03", "Andravoahangy", "TANA CENTRE"),
    ("MG0010004", "A04", "Imerinafovoany", "TANA CENTRE"),
    ("MG0010005", "A05", "Andoharanofotsy", "TANA CENTRE"),
    ("MG0010006", "A06", "Anosizato", "TANA AVARADRANO"),
    ("MG0010007", "A07", "Ankadidramamy", "TANA AVARADRANO"),
    ("MG0010008", "A08", "Itaosy", "TANA AVARADRANO"),
    ("MG0010009", "A09", "Ankorondrano", "TANA CENTRE"),
    ("MG0010010", "A10", "Tsaralalana", "TANA CENTRE"),
    ("MG0010011", "A11", "Antsirabe", "SUD"),
    ("MG0010012", "A12", "By Pass", "TANA ATSIMONDRANO"),
    ("MG0010013", "A13", "Ilafy", "TANA ATSIMONDRANO"),
    ("MG0010021", "A21", "Antsiranana", "NORD"),
    ("MG0010022", "A22", "Nosy Be", "NORD"),
    ("MG0010023", "A23", "Sambava", "NORD"),
    ("MG0010024", "A24", "Ambanja", "NORD"),
    ("MG0010025", "A25", "Antalaha", "NORD"),
    ("MG0010031", "A31", "Fianarantsoa", "SUD"),
    ("MG0010041", "A41", "Mahajanga", "EST"),
    ("MG0010051", "A51", "Moramanga", "EST"),
    ("MG0010052", "A52", "Ambatondrazaka", "EST"),
    ("MG0010053", "A53", "TANAMBAO", "SUD"),
    ("MG0010054", "A54", "Ankirihiry", "EST"),
    ("MG0010061", "A61", "Toliara", "SUD"),
    ("MG0011001", "A01", "Andavamamba", "TANA CENTRE"),
)


def migrate_agence():
    db = DB()
    conn = db.connect()
    try:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS zone (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(50) UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS agence (
                id INT AUTO_INCREMENT PRIMARY KEY,
                code VARCHAR(20) UNIQUE NOT NULL,
                souscode VARCHAR(10) UNIQUE NOT NULL,
                nom VARCHAR(100) NOT NULL,
                id_zone INT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_code (code),
                INDEX idx_souscode (souscode),
                INDEX idx_zone (id_zone),
                FOREIGN KEY (id_zone) REFERENCES zone(id) ON DELETE SET NULL
            )
        """))

        insert_zone = text("INSERT IGNORE INTO zone (nom) VALUES (:nom)")
        conn.execute(insert_zone, [{"nom": name} for name in ZONES])
        zone_rows = conn.execute(text("SELECT id, nom FROM zone")).fetchall()
        zone_ids = {row.nom: row.id for row in zone_rows if row.nom in ZONES}

        missing_zones = set(ZONES) - zone_ids.keys()
        if missing_zones:
            raise RuntimeError(f"Zones non créées: {', '.join(sorted(missing_zones))}")

        insert_agence = text("""
            INSERT IGNORE INTO agence (code, souscode, nom, id_zone)
            VALUES (:code, :souscode, :nom, :id_zone)
        """)
        agence_rows = [
            {
                "code": code,
                "souscode": souscode,
                "nom": nom,
                "id_zone": zone_ids[zone_name],
            }
            for code, souscode, nom, zone_name in AGENCES
        ]
        conn.execute(insert_agence, agence_rows)
        conn.commit()
        print("Migration des zones et agences terminée.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    migrate_agence()