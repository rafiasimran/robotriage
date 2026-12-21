import csv,io,json,unittest
from api.session_report import app
from robotriage.session_report import build,evaluate,result_id
from robotriage.web import get_catalogue

class Reports(unittest.TestCase):
    def setUp(self):
        self.args={"scenario":"recording-gap","commands":["pickup","grip","place","release"]}
        self.e=evaluate("arm",self.args);self.rid=result_id(self.e)
    def test_csv_missing(self):
        b,ctype,name=build("arm",self.args,self.rid,"csv")
        rows=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
        self.assertEqual(len(rows),4);self.assertEqual([r["step"] for r in rows if r["capture"]=="missing"],["2","4"])
        self.assertEqual(rows[1]["tip_x_m"],"");self.assertTrue(name.endswith(".csv"))
    def test_pdf(self):
        b,_,_=build("arm",self.args,self.rid,"pdf")
        self.assertTrue(b.startswith(b"%PDF-1.4"));self.assertIn(b"Capture: 2 / 4",b);self.assertIn(b"structural QA: FAIL",b);self.assertIn(self.rid.encode(),b)
        start=int(b.split(b"startxref\n")[1].splitlines()[0]);self.assertEqual(b[start:start+4],b"xref")
    def test_undo_digest(self):
        undo={**self.args,"commands":self.args["commands"][:-1]}
        with self.assertRaises(ValueError):build("arm",undo,self.rid,"pdf")
        r=evaluate("arm",undo);b,_,_=build("arm",undo,result_id(r),"json");self.assertEqual(json.loads(b)["state"]["task_success"],False)
    def test_cart_and_learning(self):
        for lab,inputs in [("cart",{"scenario_id":next(iter(get_catalogue())),"commands":["east"]}),("learning",{"seed":7,"budget":12,"gap_pct":30})]:
            r=evaluate(lab,inputs);rid=result_id(r)
            for format in ("pdf","csv","json"):
                b,ctype,name=build(lab,inputs,rid,format);self.assertTrue(b);self.assertIn(rid[:12],name)
    def test_api(self):
        def req(data):
            b=json.dumps(data).encode();status=[];headers=[]
            e={"REQUEST_METHOD":"POST","CONTENT_TYPE":"application/json","CONTENT_LENGTH":str(len(b)),"wsgi.input":io.BytesIO(b)}
            result=b"".join(app(e,lambda s,h:(status.append(s),headers.extend(h))))
            return status[0],dict(headers),result
        payload={"lab":"arm","inputs":self.args,"expected_id":self.rid,"format":"pdf"}
        status,h,b=req(payload);self.assertEqual(status,"200 OK");self.assertEqual(h["Content-Type"],"application/pdf");self.assertIn(".pdf",h["Content-Disposition"])
        self.assertEqual(req({**payload,"expected_id":"bad"})[0],"400 Bad Request")
        self.assertEqual(req({**payload,"format":"exe"})[0],"400 Bad Request")
if __name__=="__main__":unittest.main()
