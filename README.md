# Algeria Cities 2025 🇩🇿

A comprehensive database of Algeria's administrative divisions, updated with the 2025 administrative reform that introduced 11 new wilayas.

## What's Inside

- **69 Wilayas** (48 original + 10 from 2019 + 11 new from 2025)
- **1,541 Communes** with both Arabic and Latin names
- Available in multiple formats: SQL, JSON, and XML

## The New Wilayas (59-69)

The 2025 reform added these wilayas:

| Code | Wilaya | Arabic |
|------|--------|--------|
| 59 | Aflou | أفلو |
| 60 | El Abiodh Sidi Cheikh | الأبيض سيدي الشيخ |
| 61 | El Aricha | العريشة |
| 62 | El Kantara | القنطرة |
| 63 | Barika | بريكة |
| 64 | Bou Saada | بوسعادة |
| 65 | Bir El Ater | بير العاتر |
| 66 | Ksar El Boukhari | قصر البخاري |
| 67 | Ksar Chellala | قصر الشلالة |
| 68 | Ain Oussara | عين وسارة |
| 69 | Messaad | مسعد |

## Files

```
├── sql/
│   └── cities.sql          # Compatible with all sql drivers
├── json/
│   └── cities.json         # Ready for APIs and web apps
├── xml/
│   └── cities.xml          # For enterprise systems
└── generate_export.py      # Auto-generate JSON/XML from SQL
```

## Quick Start

### Generate Exports

Automatically generate JSON and XML files from SQL updates:

```bash
python generate_export.py
```

This script:
- Reads all `.sql` files from `sql/` directory
- Creates a temporary SQLite database
- Dynamically detects table schema (no hardcoding)
- Generates JSON and XML with proper structure
- Auto-calculates metadata (counts, dates)
- Cleans up temporary files

### SQL
```sql
-- Import into your database
psql your_database < sql/cities.sql
```

### JSON
```javascript
const data = require('./json/cities.json');
console.log(data.total_wilayas); // 69
console.log(data.total_communes); // 1541
```

### XML
```xml
<!-- Root element contains metadata, wilayas, and communes -->
<algeria_administrative_divisions>
  <metadata>...</metadata>
  <wilayas>...</wilayas>
  <communes>...</communes>
</algeria_administrative_divisions>
```

## Data Structure

### Wilayas
| Field | Type | Description |
|-------|------|-------------|
| `wilaya_id` | INTEGER | Unique identifier (1-69) |
| `wilaya_name_latin` | VARCHAR | Latin/French name |
| `wilaya_name_arabic` | VARCHAR | Arabic name |
| `lat_dd` | DECIMAL | Latitude (WGS 84 decimal degrees) |
| `lon_dd` | DECIMAL | Longitude (WGS 84 decimal degrees) |
| `lat_dms` | VARCHAR | Latitude (degrees°minutes′seconds″) |
| `lon_dms` | VARCHAR | Longitude (degrees°minutes′seconds″) |

### Communes
| Field | Type | Description |
|-------|------|-------------|
| `commune_id` | INTEGER | Unique identifier (1-1541) |
| `wilaya_id` | INTEGER | Parent wilaya (1-69) |
| `commune_name_arabic` | VARCHAR | Arabic name |
| `commune_name_latin` | VARCHAR | Latin/French name |

## Updating Data

1. Edit `sql/cities.sql` with your changes
2. Run `python generate_export.py`
3. JSON and XML files are automatically updated

## Notes

- All data reflects the official 2025 administrative organization
- Communes are properly reassigned to their new wilayas
- Names include proper handling of special characters and apostrophes

## License

Public domain. Use it however you want.

---

Made with ❤️ for Algeria
