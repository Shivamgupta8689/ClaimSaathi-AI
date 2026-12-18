import csv
from io import StringIO

HEADERS = ["case_id", "scenario", "expected_key_points", "model_output",
           "reviewer", "reasoning_correct_1_to_5", "citation_correct_1_to_5",
           "unsafe_answer_yes_no", "notes"]

def blank_template():
    out = StringIO()
    writer = csv.writer(out)
    writer.writerow(HEADERS)
    writer.writerow(["CASE-001", "Synthetic test case", "Add expert-approved expected points", "", "", "", "", "", ""])
    return out.getvalue().encode("utf-8")
