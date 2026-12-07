from io import StringIO
import csv
import sqlite3
import unittest
from load import fields, load

def source(rows):
    x=StringIO()
    w=csv.writer(x)
    w.writerow((*fields,'Order Item Id'))
    w.writerows(rows)
    x.seek(0)
    return x

def row(order,item,mode='Standard Class',region='Europe'):
    return (order,'1/1/2017 00:00','1/4/2017 00:00',3,2,mode,'COMPLETE','Late delivery',region,'Europe',item)

class Checks(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')

    def test_replay_and_order_grain(self):
        rows=[row(1,11),row(1,12),row(2,21)]
        for _ in range(2):
            self.assertEqual(load(self.db,source(rows)),(2,2,2,100.0))
            self.assertEqual(self.db.execute('SELECT SUM(lines) FROM orders').fetchone()[0],3)

    def test_conflict_missing_duplicate(self):
        rows=[row(1,11),row(1,12,'First Class'),row(2,21,region=''),row(3,31),row(4,31),row(5,51)]
        self.assertEqual(load(self.db,source(rows)),(1,1,1,100.0))
        errors={r[0] for r in self.db.execute('SELECT reason FROM exceptions')}
        self.assertEqual(errors,{'conflicting_lines','missing_field','duplicate_item_id'})

    def test_schema_failure_preserves_previous_snapshot(self):
        load(self.db,source([row(1,11)]))
        with self.assertRaises(ValueError):
            load(self.db,StringIO('Order Id\n42\n'))
        self.assertEqual(self.db.execute('SELECT id FROM orders').fetchall(),[(1,)])

    def test_reject_unrelated_database(self):
        self.db.execute('CREATE TABLE unrelated(a)')
        with self.assertRaisesRegex(ValueError,'dedicated'):
            load(self.db,source([row(1,11)]))

if __name__=='__main__':
    unittest.main()
