"""Local browser smoke (requires Playwright and Chromium)."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import io, os, json
from playwright.sync_api import sync_playwright
from api.arm import app
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  path={"/arm.html":"docs/arm.html","/":"showcase/index.html","/training.html":"docs/training.html"}.get(self.path)
  if path:
   b=Path(path).read_bytes();self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8");self.end_headers();self.wfile.write(b)
  else:self.send_error(404)
 def do_POST(self):
  if self.path!="/api/arm":self.send_error(404);return
  n=int(self.headers.get("Content-Length","0"))
  env={"REQUEST_METHOD":"POST","HTTP_HOST":self.headers["Host"],"HTTP_ORIGIN":self.headers.get("Origin"),"CONTENT_LENGTH":str(n),"CONTENT_TYPE":self.headers.get("Content-Type",""),"wsgi.input":io.BytesIO(self.rfile.read(n))}
  def start(status,headers):
   self.send_response(int(status.split()[0]));[self.send_header(k,v) for k,v in headers];self.end_headers()
  self.wfile.write(b"".join(app(env,start)))
server=ThreadingHTTPServer(("127.0.0.1",0),Handler);Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get("CHROME_PATH","/usr/bin/chromium"),headless=True)
 page=browser.new_page(viewport={"width":1360,"height":900})
 errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
 page.goto(f"http://127.0.0.1:{server.server_port}/arm.html")
 page.locator("#status").filter(has_text="Command 0").wait_for()
 page.screenshot(path="arm-desktop.png",full_page=True)
 for scenario,coverage in [("nominal","100%"),("recording-gap","50%")]:
  page.select_option("#scenario",scenario)
  page.locator("#status").filter(has_text="Command 0").wait_for()
  for i,cmd in enumerate(["pickup","grip","place","release"],1):
   page.locator(f'[data-cmd="{cmd}"]').click()
   page.locator("#status").filter(has_text=f"Command {i} /").wait_for()
  assert page.locator("#outcome").inner_text()=="Complete"
  assert page.locator("#coverage").inner_text()==coverage
  if scenario=="recording-gap":
   assert "FAIL" in page.locator("#quality").inner_text()
   page.locator("#replay").fill("2")
   assert "Missing capture" in page.locator("#frame").inner_text()
   page.locator("#live").click()
  else:assert "PASS" in page.locator("#quality").inner_text()
 page.set_viewport_size({"width":390,"height":844})
 page.screenshot(path="arm-mobile.png",full_page=True)
 assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
 page.get_by_role("link",name="← Back to showcase").click()
 page.get_by_role("link",name="Manipulation Lab",exact=True).click()
 page.locator("#status").filter(has_text="Command 0").wait_for()
 assert not errors,errors
 browser.close()
server.shutdown()
print("Browser smoke passed: nominal, gap, replay, mobile overflow, home navigation")
