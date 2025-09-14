from lxml import etree
import gzip
import sqlite3
import json

gz_file = "official-cpe-dictionary_v2.3 (3).xml.gz"

# Decompress the gz file
with gzip.open(gz_file, 'rb') as f:
    xml_bytes = f.read()

# Parse XML with namespace
parser = etree.XMLParser(recover=True, encoding="utf-8")
root = etree.fromstring(xml_bytes, parser)

# Namespace map
ns = {
    'cpe': 'http://cpe.mitre.org/dictionary/2.0',
    'cpe23': 'http://scap.nist.gov/schema/cpe-extension/2.3'
}

cpe_entries = []

for cpe_item in root.findall(".//cpe:cpe-item", namespaces=ns):
    # Title
    title_elem = cpe_item.find("cpe:title", namespaces=ns)
    title_text = title_elem.text if title_elem is not None else None

    # CPE 2.2 URI and deprecation
    cpe22_elem = cpe_item.find("cpe:cpe22-item", namespaces=ns)
    cpe_22_uri = cpe22_elem.get("name") if cpe22_elem is not None else None
    deprecation_22 = cpe22_elem.get("deprecated") if cpe22_elem is not None else None

    # CPE 2.3 URI and deprecation
    cpe23_elem = cpe_item.find("cpe23:cpe23-item", namespaces=ns)
    cpe_23_uri = cpe23_elem.get("name") if cpe23_elem is not None else None
    deprecation_23 = cpe23_elem.get("deprecated") if cpe23_elem is not None else None

    # References
    refs = [r.get("href") for r in cpe_item.findall("cpe:references/cpe:reference", namespaces=ns) if r.get("href")]

    cpe_entries.append({
        "title": title_text,
        "cpe_22_uri": cpe_22_uri,
        "cpe_23_uri": cpe_23_uri,
        "references": refs,
        "deprecation_22": deprecation_22,
        "deprecation_23": deprecation_23
    })


# print("cpe entries:", cpe_entries)


# --- Database part ---
conn = sqlite3.connect("cpe_database.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS cpe_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cpe_title TEXT,
    cpe_22_uri TEXT,
    cpe_23_uri TEXT,
    reference_links TEXT,
    cpe_22_deprecation_date DATE,
    cpe_23_deprecation_date DATE
)
""")

for entry in cpe_entries:
    cursor.execute("""
        INSERT INTO cpe_entries (
            cpe_title, cpe_22_uri, cpe_23_uri, reference_links, cpe_22_deprecation_date, cpe_23_deprecation_date
        ) VALUES (?, ?, ?, ?, ?, ?)
    """, (
        entry["title"],
        entry["cpe_22_uri"],
        entry["cpe_23_uri"],
        json.dumps(entry["references"]),
        entry["deprecation_22"],
        entry["deprecation_23"]
    ))

conn.commit()
conn.close()
print(f"Saved {len(cpe_entries)} CPE entries to 'cpe_database.db' successfully!")
