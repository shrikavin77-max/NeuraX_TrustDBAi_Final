import sqlite3
from app.config import SAMPLE_DATA_DIR
from app.core.offline_engine import OfflineNLEngine
from app.core.answer_verifier import AnswerVerifier


def test_attendance_matches_class_counts():
    with sqlite3.connect(SAMPLE_DATA_DIR / 'college_records.db') as c:
        rows = c.execute('select attended_classes,total_classes,attendance_percentage from attendance').fetchall()
    assert rows and all(0 <= n <= total and abs(n * 100 / total - pct) <= .005 for n,total,pct in rows)


def test_unrounded_schema_aggregate():
    schema = {'tables':[{'name':'products','columns':[{'name':'price','type':'REAL'}]}]}
    sql = OfflineNLEngine.analyze_and_generate('Average price from products?', schema)['sql']
    assert 'AVG(' in sql and 'ROUND' not in sql
    assert 'COUNT(*)' in OfflineNLEngine.analyze_and_generate('Count products?', schema)['sql']


def test_ranking_preserves_attribution():
    rows = [dict(name='Lee', cgpa=9.5),dict(name='Sam', cgpa=8.2)]
    def check(text):
        return AnswerVerifier._check_claim_row_attribution(text,rows,['name','cgpa'])['passed']
    assert check('The top 2 students are Lee (9.5 CGPA), and Sam (8.2 CGPA).')
    assert not check('The top 2 students are Lee (8.2 CGPA), and Sam (9.5 CGPA).')

