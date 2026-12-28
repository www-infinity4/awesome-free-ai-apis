import sqlite3
import subprocess
import tempfile
import shutil
import time
from pathlib import Path

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS language_experiments (
    id INTEGER PRIMARY KEY,
    language TEXT,
    experiment TEXT,
    expected TEXT,
    observed TEXT,
    status TEXT,
    seconds REAL,
    created REAL
)
""")

tests = [
    ("Python", "python", "test.py",
     "print(sum(range(1,101)))",
     None, ["python","test.py"]),

    ("Java", "javac", "Test.java",
     """public class Test {
        public static void main(String[] args) {
            int sum=0;
            for(int i=1;i<=100;i++) sum+=i;
            System.out.println(sum);
        }
     }""",
     ["javac","Test.java"], ["java","Test"]),

    ("JavaScript", "node", "test.js",
     """let sum=0;
     for(let i=1;i<=100;i++) sum+=i;
     console.log(sum);""",
     None, ["node","test.js"]),

    ("C", "clang", "test.c",
     """#include <stdio.h>
     int main(void) {
         int sum=0;
         for(int i=1;i<=100;i++) sum+=i;
         printf("%d\\n",sum);
         return 0;
     }""",
     ["clang","test.c","-o","test"],
     ["./test"]),

    ("C++", "clang++", "test.cpp",
     """#include <iostream>
     int main() {
         int sum=0;
         for(int i=1;i<=100;i++) sum+=i;
         std::cout << sum << std::endl;
     }""",
     ["clang++","test.cpp","-o","test"],
     ["./test"]),

    ("Rust", "rustc", "test.rs",
     """fn main() {
         let sum: i32 = (1..=100).sum();
         println!("{}",sum);
     }""",
     ["rustc","test.rs","-o","test"],
     ["./test"]),

    ("Go", "go", "test.go",
     """package main
     import "fmt"
     func main() {
         sum := 0
         for i:=1;i<=100;i++ {
             sum += i
         }
         fmt.Println(sum)
     }""",
     None, ["go","run","test.go"]),

    ("Bash", "bash", "test.sh",
     """sum=0
     for ((i=1;i<=100;i++)); do
         ((sum+=i))
     done
     echo "$sum"
     """,
     None, ["bash","test.sh"])
]

expected = "5050"
counts = {"PASS":0,"FAIL":0,"SKIP":0}

def record(language, observed, status, elapsed):
    db.execute("""
    INSERT INTO language_experiments
    (language,experiment,expected,observed,
     status,seconds,created)
    VALUES (?,?,?,?,?,?,?)
    """, (
        language,"integer summation",
        expected,observed,status,
        elapsed,time.time()
    ))
    db.commit()
    counts[status] += 1
    print(language, "|", status,
          "| RESULT:", observed,
          "| SECONDS:", round(elapsed,4),
          flush=True)

for language,tool,file,code,build,run in tests:
    start = time.monotonic()

    if not shutil.which(tool):
        record(language,"runtime unavailable",
               "SKIP",0)
        continue

    try:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,file).write_text(code)

            if build:
                subprocess.run(
                    build,cwd=tmp,
                    capture_output=True,
                    check=True,timeout=60
                )

            result = subprocess.run(
                run,cwd=tmp,
                capture_output=True,
                text=True,
                check=True,timeout=60
            )

            observed = result.stdout.strip()
            status = (
                "PASS" if observed == expected
                else "FAIL"
            )

    except Exception as e:
        observed = str(e)
        status = "FAIL"

    record(language,observed,status,
           time.monotonic()-start)

# Native SQL computation
start = time.monotonic()

observed = str(db.execute("""
WITH RECURSIVE numbers(n) AS (
    SELECT 1
    UNION ALL
    SELECT n+1 FROM numbers WHERE n<100
)
SELECT SUM(n) FROM numbers
""").fetchone()[0])

record("SQL",observed,
       "PASS" if observed == expected else "FAIL",
       time.monotonic()-start)

print("\n=== MULTILINGUAL RECEIPT ===")
for status,count in counts.items():
    print(status,count)

print("TOTAL EXPERIMENTS:",db.execute(
    "SELECT COUNT(*) FROM language_experiments"
).fetchone()[0])

print("INTEGRITY:",db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
