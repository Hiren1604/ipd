import os
import json
from neo4j import GraphDatabase

# --------- Neo4j connection ---------
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "khushi@parekh1234"
DATABASE_NAME = "legalcase"
# ------------------------------------

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# Folder that contains ALL JSON files directly
BASE_PATH = r"C:\Users\Niharika\OneDrive\Desktop\IPd\cases_json_hiren"


def import_cases():

    with driver.session(database=DATABASE_NAME) as session:

        print(f"\n📌 Processing JSON folder: {BASE_PATH}")

        for json_file in os.listdir(BASE_PATH):

            if not json_file.endswith(".json"):
                continue

            # ---------------- Determine year from filename ----------------
            if len(json_file) >= 4 and json_file[:4].isdigit():
                file_year = int(json_file[:4])
            else:
                file_year = 2010  # fallback if filename doesn't start with a year

            # Skip files with year < 2010
            if file_year < 2010:
                print(f"   ⏭ Skipping {json_file} (year {file_year} < 2010)")
                continue

            year = file_year  # use filename year for node

            file_path = os.path.join(BASE_PATH, json_file)

            # ---------------- Load JSON ----------------
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # -------- Extract Data --------
            title = data.get("case_title", json_file)
            court = data.get("court", "")
            date = data.get("date", "")
            author = data.get("author", "")
            bench = data.get("bench", [])
            laws = data.get("laws_mentioned", [])
            cases_cited = data.get("cases_cited", [])
            sections = data.get("sections", [])
            source_file = data.get("source_file", json_file)

            # ---------------- Create CASE node ----------------
            result = session.run(
                """
                MERGE (c:Case {title: $title})
                ON CREATE SET
                    c.elementId = randomUUID(),
                    c.court = $court,
                    c.date = $date,
                    c.year = $year,
                    c.author = $author,
                    c.source_file = $source
                RETURN elementId(c) AS cid
                """,
                title=title,
                court=court,
                date=date,
                year=year,
                author=author,
                source=source_file
            )

            result_row = result.single()
            if result_row is None:
                print(f"❌ Failed to create node for {json_file}")
                continue

            case_id = result_row["cid"]

            # ---------------- Judges ----------------
            for judge in bench:
                session.run(
                    """
                    MERGE (j:Judge {name: $judge})
                    WITH j
                    MATCH (c:Case) WHERE elementId(c) = $cid
                    MERGE (c)-[:JUDGED_BY]->(j)
                    """,
                    judge=judge, cid=case_id
                )

            # ---------------- Sections (laws) ----------------
            for law in laws:
                session.run(
                    """
                    MERGE (s:Section {name: $law})
                    WITH s
                    MATCH (c:Case) WHERE elementId(c) = $cid
                    MERGE (c)-[:MENTIONS_SECTION]->(s)
                    """,
                    law=law, cid=case_id
                )

            # ---------------- Case Citations ----------------
            for cited_case in cases_cited:
                session.run(
                    """
                    MERGE (cc:Case {title: $cited})
                    WITH cc
                    MATCH (c:Case) WHERE elementId(c) = $cid
                    MERGE (c)-[:CITES]->(cc)
                    """,
                    cited=cited_case,
                    cid=case_id
                )

            # ---------------- Chunks + Ordering ----------------
            previous_chunk_id = None

            for section in sections:
                section_name = section["name"]

                for chunk_text in section["chunks"]:

                    res = session.run(
                        """
                        CREATE (ch:Chunk {
                            id: randomUUID(),
                            text: $text,
                            section: $section
                        })
                        WITH ch
                        MATCH (c:Case) WHERE elementId(c) = $cid
                        MERGE (c)-[:HAS_CHUNK]->(ch)
                        RETURN elementId(ch) AS chid
                        """,
                        text=chunk_text,
                        section=section_name,
                        cid=case_id
                    )

                    current_chunk_id = res.single()["chid"]

                    # Connect chunks sequentially
                    if previous_chunk_id:
                        session.run(
                            """
                            MATCH (p:Chunk), (n:Chunk)
                            WHERE elementId(p) = $prev AND elementId(n) = $curr
                            MERGE (p)-[:NEXT]->(n)
                            """,
                            prev=previous_chunk_id,
                            curr=current_chunk_id
                        )

                    previous_chunk_id = current_chunk_id

            print(f"   ✔ Imported case: {title} (Year: {year})")

    print("\n🎉 ALL CASES SUCCESSFULLY IMPORTED INTO NEO4J!")


if __name__ == "__main__":
    import_cases()
