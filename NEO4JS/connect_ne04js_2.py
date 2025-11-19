import os
import json
from neo4j import GraphDatabase

# --------- Neo4j connection ---------
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "khushi@parekh1234" 
DATABASE_NAME = "legalcase"   # << YOU SAID THIS IS YOUR DB
# ------------------------------------

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# Path to folder containing year folders with JSON
BASE_PATH = r"C:\Users\Niharika\OneDrive\Desktop\IPd\case_json_kk"


def import_cases():

    with driver.session(database=DATABASE_NAME) as session:

        for year in os.listdir(BASE_PATH):
            year_path = os.path.join(BASE_PATH, year)

            if not os.path.isdir(year_path):
                continue

            print(f"\n📌 Processing year folder: {year}")

            for json_file in os.listdir(year_path):
                if not json_file.endswith(".json"):
                    continue

                file_path = os.path.join(year_path, json_file)

                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                title = data.get("case_title", json_file)
                court = data.get("court", "")
                date = data.get("date", "")
                author = data.get("author", "")
                bench = data.get("bench", [])
                laws = data.get("laws_mentioned", [])
                cases_cited = data.get("cases_cited", [])
                sections = data.get("sections", [])
                source_file = data.get("source_file", json_file)

                # ---------- CREATE CASE NODE ----------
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
                    year=int(year),
                    author=author,
                    source=source_file
                )

                case_id = result.single()["cid"]

                # ---------- RELATE JUDGES ----------
                for judge in bench:
                    session.run(
                        """
                        MERGE (j:Judge {name: $judge})
                        WITH j
                        MATCH (c:Case) WHERE elementId(c) = $cid
                        MERGE (c)-[:JUDGED_BY]->(j)
                        """,
                        judge=judge,
                        cid=case_id
                    )

                # ---------- RELATE LEGAL SECTIONS ----------
                for law in laws:
                    session.run(
                        """
                        MERGE (s:Section {name: $sec})
                        WITH s
                        MATCH (c:Case) WHERE elementId(c) = $cid
                        MERGE (c)-[:MENTIONS_SECTION]->(s)
                        """,
                        sec=law,
                        cid=case_id
                    )

                # ---------- RELATE CASE CITATIONS ----------
                for cited in cases_cited:
                    session.run(
                        """
                        MERGE (cc:Case {title: $cited})
                        WITH cc
                        MATCH (c:Case) WHERE elementId(c) = $cid
                        MERGE (c)-[:CITES]->(cc)
                        """,
                        cited=cited,
                        cid=case_id
                    )

                # ---------- CREATE CHUNKS + CHUNK ORDER ----------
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
                            RETURN ch.elementId AS chid
                            """,
                            text=chunk_text,
                            section=section_name,
                            cid=case_id
                        )

                        current_chunk_id = res.single()["chid"]

                        if previous_chunk_id:
                            session.run(
                                """
                                MATCH (p:Chunk), (n:Chunk)
                                WHERE p.elementId = $prev AND n.elementId = $curr
                                MERGE (p)-[:NEXT]->(n)
                                """,
                                prev=previous_chunk_id,
                                curr=current_chunk_id
                            )

                        previous_chunk_id = current_chunk_id

                print(f"   ✔ Imported case: {title}")

    print("\n🎉 ALL CASES SUCCESSFULLY IMPORTED INTO NEO4J!")


if __name__ == "__main__":
    import_cases()
