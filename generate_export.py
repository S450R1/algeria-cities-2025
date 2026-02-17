#!/usr/bin/env python3
"""
Automated XML/JSON generator from SQL files using SQLite.
Dynamically detects schema and generates exports without manual updates.
"""

import json
import sqlite3
import tempfile
import os
import xml.etree.ElementTree as ET
from xml.dom import minidom
from datetime import datetime
from pathlib import Path


class AlgeriaDataExporter:
    def __init__(self, base_dir: str | None = None):
        if base_dir is None:
            base_dir = str(Path(__file__).parent)
        self.base_dir = Path(base_dir)
        self.sql_dir = self.base_dir / "sql"
        self.json_dir = self.base_dir / "json"
        self.xml_dir = self.base_dir / "xml"
        self.temp_db_path: str | None = None
        self.conn: sqlite3.Connection | None = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
        return False

    def cleanup(self):
        """Clean up temporary database connection and files."""
        if self.conn:
            self.conn.close()
            self.conn = None
        if self.temp_db_path and os.path.exists(self.temp_db_path):
            os.remove(self.temp_db_path)
            self.temp_db_path = None

    def load_sql_files(self) -> list[str]:
        """Read all SQL files from the sql directory."""
        sql_contents = []
        if not self.sql_dir.exists():
            raise FileNotFoundError(f"SQL directory not found: {self.sql_dir}")

        sql_files = sorted(self.sql_dir.glob("*.sql"))
        if not sql_files:
            raise FileNotFoundError(f"No SQL files found in {self.sql_dir}")

        for sql_file in sql_files:
            with open(sql_file, "r", encoding="utf-8") as f:
                content = f.read()
                sql_contents.append(content)
                print(f"Loaded: {sql_file.name}")

        return sql_contents

    def create_sqlite_db(self, sql_contents: list[str]) -> sqlite3.Connection:
        """Create temporary SQLite database and execute SQL scripts."""
        fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)

        self.conn = sqlite3.connect(self.temp_db_path)
        self.conn.row_factory = sqlite3.Row

        for sql_content in sql_contents:
            try:
                self.conn.executescript(sql_content)
            except sqlite3.Error as e:
                print(f"Warning: SQL execution error: {e}")
                continue

        self.conn.commit()
        return self.conn

    def get_table_names(self) -> list[str]:
        """Dynamically discover all user tables in the database."""
        assert self.conn is not None
        cursor = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        return [row["name"] for row in cursor.fetchall()]

    def get_table_schema(self, table_name: str) -> list[dict]:
        """Get column information for a table."""
        assert self.conn is not None
        cursor = self.conn.execute(f"PRAGMA table_info({table_name})")
        columns = []
        for row in cursor.fetchall():
            columns.append(
                {
                    "name": row["name"],
                    "type": row["type"],
                    "notnull": bool(row["notnull"]),
                    "pk": bool(row["pk"]),
                }
            )
        return columns

    def get_table_data(self, table_name: str) -> list[dict]:
        """Fetch all data from a table as list of dicts."""
        assert self.conn is not None
        columns = self.get_table_schema(table_name)
        column_names = [col["name"] for col in columns]

        cursor = self.conn.execute(f"SELECT * FROM {table_name} ORDER BY rowid")
        rows = []
        for row in cursor.fetchall():
            row_dict = {}
            for col_name in column_names:
                value = row[col_name]
                row_dict[col_name] = value
            rows.append(row_dict)
        return rows

    def get_row_count(self, table_name: str) -> int:
        """Get the number of rows in a table."""
        assert self.conn is not None
        cursor = self.conn.execute(f"SELECT COUNT(*) as count FROM {table_name}")
        return cursor.fetchone()["count"]

    def detect_metadata(self) -> dict:
        """Auto-detect metadata from database content."""
        table_names = self.get_table_names()
        metadata = {
            "description": "Algeria Administrative Divisions Database",
            "generated": datetime.now().strftime("%Y-%m-%d"),
            "reform": "2025 Administrative Reform",
            "tables": {},
        }

        for table_name in table_names:
            count = self.get_row_count(table_name)
            metadata["tables"][table_name] = count
            if "wilaya" in table_name.lower():
                metadata["total_wilayas"] = count
            elif "commune" in table_name.lower():
                metadata["total_communes"] = count

        return metadata

    def generate_json(self) -> dict:
        """Generate JSON structure from database content."""
        table_names = self.get_table_names()
        metadata = self.detect_metadata()

        result = {
            "description": metadata["description"],
            "generated": metadata["generated"],
            "reform": metadata["reform"],
        }

        if "total_wilayas" in metadata:
            result["total_wilayas"] = metadata["total_wilayas"]
        if "total_communes" in metadata:
            result["total_communes"] = metadata["total_communes"]

        priority_order = ["wilayas", "communes"]
        sorted_tables = []
        for t in priority_order:
            if t in table_names:
                sorted_tables.append(t)
        for t in table_names:
            if t not in sorted_tables:
                sorted_tables.append(t)

        for table_name in sorted_tables:
            rows = self.get_table_data(table_name)
            result[table_name] = rows

        return result

    def generate_xml(self) -> ET.Element:
        """Generate XML structure from database content."""
        table_names = self.get_table_names()
        metadata = self.detect_metadata()

        root = ET.Element("algeria_administrative_divisions")

        meta_elem = ET.SubElement(root, "metadata")
        ET.SubElement(meta_elem, "description").text = metadata["description"]
        ET.SubElement(meta_elem, "generated").text = metadata["generated"]
        ET.SubElement(meta_elem, "reform").text = metadata["reform"]
        if "total_wilayas" in metadata:
            ET.SubElement(meta_elem, "total_wilayas").text = str(
                metadata["total_wilayas"]
            )
        if "total_communes" in metadata:
            ET.SubElement(meta_elem, "total_communes").text = str(
                metadata["total_communes"]
            )

        priority_order = ["wilayas", "communes"]
        sorted_tables = []
        for t in priority_order:
            if t in table_names:
                sorted_tables.append(t)
        for t in table_names:
            if t not in sorted_tables:
                sorted_tables.append(t)

        for table_name in sorted_tables:
            table_elem = ET.SubElement(root, table_name)
            rows = self.get_table_data(table_name)

            for row in rows:
                row_elem = ET.SubElement(
                    table_elem,
                    table_name[:-1] if table_name.endswith("s") else table_name,
                )
                for col_name, value in row.items():
                    col_elem = ET.SubElement(row_elem, col_name)
                    if value is not None:
                        col_elem.text = str(value)

        return root

    def prettify_xml(self, elem: ET.Element) -> str:
        """Return a pretty-printed XML string."""
        rough_string = ET.tostring(elem, encoding="unicode")
        reparsed = minidom.parseString(rough_string)
        pretty = reparsed.toprettyxml(indent="  ", encoding=None)
        lines = pretty.split("\n")
        filtered = [line for line in lines if line.strip()]
        return "\n".join(filtered)

    def export_json(self, filename: str = "cities.json") -> str:
        """Export database content to JSON file."""
        self.json_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.json_dir / filename

        data = self.generate_json()
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"Generated: {output_path}")
        return str(output_path)

    def export_xml(self, filename: str = "cities.xml") -> str:
        """Export database content to XML file."""
        self.xml_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.xml_dir / filename

        root = self.generate_xml()
        pretty_xml = self.prettify_xml(root)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(pretty_xml)

        print(f"Generated: {output_path}")
        return str(output_path)

    def run(self) -> dict[str, str]:
        """Execute the full export pipeline."""
        print("=" * 50)
        print("Algeria Data Exporter")
        print("=" * 50)

        print("\n[1/5] Loading SQL files...")
        sql_contents = self.load_sql_files()

        print("\n[2/5] Creating SQLite database...")
        self.create_sqlite_db(sql_contents)

        print("\n[3/5] Discovering tables...")
        tables = self.get_table_names()
        for table in tables:
            count = self.get_row_count(table)
            print(f"  - {table}: {count} rows")

        print("\n[4/5] Generating JSON export...")
        json_path = self.export_json()

        print("\n[5/5] Generating XML export...")
        xml_path = self.export_xml()

        print("\n" + "=" * 50)
        print("Export complete!")
        print("=" * 50)

        return {"json": json_path, "xml": xml_path}


def main():
    """Main entry point."""
    with AlgeriaDataExporter() as exporter:
        try:
            result = exporter.run()
            print("\nOutput files:")
            print(f"  JSON: {result['json']}")
            print(f"  XML:  {result['xml']}")
        except Exception as e:
            print(f"Error: {e}")
            raise


if __name__ == "__main__":
    main()
