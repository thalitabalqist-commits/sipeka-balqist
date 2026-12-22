import io,unittest
import numpy as np
import pandas as pd
from core import *
class TestSIPEKA(unittest.TestCase):
    def setUp(self):
        self.d=pd.DataFrame({'Wilayah':[REGIONS[0],REGIONS[0],REGIONS[0],REGIONS[1],REGIONS[1],REGIONS[2],REGIONS[3],REGIONS[3]],'Lokasi':['A',' A ','B','C','D','E','F','G'],'Waktu Kejadian':['05/07/2025 18.00.00','05/07/2025 18.00.00','06/07/2025 05.59.00','07/08/2025 06.00.00','08/09/2025 12.00.00','01/07/2025 23.00.00','01/10/2025 10.00.00','01/11/2025 12.00.00']})
    def test_clean_duplicates(self):
        p=prepare(self.d);self.assertEqual(p['audit']['Baris berulang menurut kunci lokasi+waktu'],1);self.assertEqual(p['features'].X1.sum(),7)
    def test_boundary_temporal(self):
        p=prepare(self.d);r=p['features'].set_index('Wilayah').loc[REGIONS[0]];self.assertEqual(r.X2,1);self.assertEqual(r.X3,1);self.assertEqual(r.X4,1)
    def test_invalid_schema(self):
        with self.assertRaises(ValueError):prepare(self.d.drop(columns='Lokasi'))
    def test_bad_excel(self):
        with self.assertRaises(ValueError):read_excel(io.BytesIO(b'broken'))
    def test_bad_rows(self):
        p=prepare(pd.concat([self.d,pd.DataFrame({'Wilayah':['Unknown',REGIONS[0]],'Lokasi':['P','Q'],'Waktu Kejadian':['05/07/2025 18.00.00','01/01/2026 10.00.00']})],ignore_index=True));self.assertEqual(p['audit']['Baris ditolak'],2)
    def test_coverage(self):
        self.assertEqual(len(prepare(self.d)['absent']),15)
    def test_one_region(self):
        with self.assertRaises(ValueError):fit_candidates(prepare(self.d.iloc[:3]))
    def test_fit_result(self):
        p=prepare(self.d);f=fit_candidates(p);r,s,z,c=result(p,f,f['suggested']);self.assertEqual(len(r),4);self.assertEqual(s.Anggota.sum(),4);self.assertTrue(np.isfinite(f['metrics'].DBI.dropna()).all());self.assertTrue(z[FEATURES].ge(0).all().all())
    def test_invalid_k(self):
        p=prepare(self.d);f=fit_candidates(p)
        with self.assertRaises(ValueError):result(p,f,20)
    def test_id_mode(self):
        df=self.d.copy();df['ID Kejadian']=['a','a','b','c','d','e','f','g'];self.assertEqual(prepare(df,'id')['features'].X1.sum(),7)
    def test_export_aggregate(self):
        p=prepare(self.d);f=fit_candidates(p);r,*_=result(p,f,f['suggested']);self.assertNotIn('Lokasi',r);self.assertNotIn('Waktu Kejadian',r);self.assertEqual(len(pd.read_csv(io.StringIO(r.to_csv(index=False)))),4)
if __name__=='__main__':unittest.main()
