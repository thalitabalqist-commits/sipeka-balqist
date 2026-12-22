"""Smoke test UI (Streamlit terbaru; data simulasi saja)."""
import unittest
from io import BytesIO
from streamlit.testing.v1 import AppTest
from demo import make_demo

class TestUI(unittest.TestCase):
    def test_navigation(self):
        app=AppTest.from_file("app.py",default_timeout=30).run()
        self.assertFalse(app.exception)
        next(b for b in app.button if b.label=="Lihat contoh dashboard").click().run()
        self.assertFalse(app.exception)
        for page in ["Data & validasi","Fitur & normalisasi","Evaluasi model","Hasil clustering","Ekspor laporan","Panduan"]:
            app.sidebar.radio[0].set_value(page).run()
            self.assertFalse(app.exception,msg=page)

    def test_upload(self):
        app=AppTest.from_file("app.py",default_timeout=30).run()
        u=app.get("file_uploader")[0]
        if not hasattr(u,"upload"): self.skipTest("Versi Streamlit belum mendukung AppTest FileUploader.")
        b=BytesIO()
        make_demo().to_excel(b,index=False)
        u.upload("simulasi.xlsx",b.getvalue(),"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.sidebar.radio[0].value,"Data & validasi")
        app.sidebar.radio[0].set_value("Hasil clustering").run()
        app.text_input[0].set_value("Padang").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Menampilkan 3 dari 19" in c.value for c in app.caption))
        app.sidebar.radio[0].set_value("Ekspor laporan").run()
        self.assertEqual(len(app.get("download_button")),7)
        app.get("file_uploader")[0].upload("salah.csv",b"not,a,valid,file\n1,2,3,4","text/csv").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)

if __name__=="__main__": unittest.main()
