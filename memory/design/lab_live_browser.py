"""Targeted post-design UI regression against existing 5173/8000 services only."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('PHEROMONE_LAB_QA_OUTPUT', str(Path(__file__).parent)))
SHOTS = OUT/"lab_screenshots"
DOWNLOADS = OUT/"lab_downloads"
API = "http://127.0.0.1:8000"
BASE = os.environ.get('PHEROMONE_QA_BASE', 'http://127.0.0.1:5173')
report = {"checks":[],"own_run_ids":[],"console_errors":[],"page_errors":[],"failed_requests":[],"screenshots":[]}


def save():
    (OUT/"lab_live_browser.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")


def check(name,actual):
    report["checks"].append({"name":name,"pass":bool(actual)})
    save()
    assert actual, name


def result_for(request,rid,timeout=40):
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        response = request.get(f"{API}/runs/{rid}/result")
        if response.status==200:
            return response.json()
        assert response.status==409, response.text()
        time.sleep(.15)
    raise AssertionError(f"Result timeout for own run {rid}")


def shot(page,name):
    destination = SHOTS/f"{name}.png"
    page.screenshot(path=destination,full_page=True)
    report["screenshots"].append(str(destination.relative_to(ROOT)))
    save()


def main():
    SHOTS.mkdir(parents=True,exist_ok=True)
    DOWNLOADS.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True,args=["--disable-gpu"])
        context = browser.new_context(viewport={"width":1440,"height":1000},accept_downloads=True,reduced_motion="reduce")
        page = context.new_page()
        page.on("console",lambda message:report["console_errors"].append(message.text) if message.type=="error" else None)
        page.on("pageerror",lambda error:report["page_errors"].append(str(error)))
        page.on("requestfailed",lambda request:report["failed_requests"].append({"url":request.url,"failure":request.failure}))
        page.goto(BASE+"/lab",wait_until="networkidle")
        page.get_by_role("heading",name="Routing laboratory",exact=True).wait_for()
        page.get_by_role("button",name="Run Live Solve",exact=True).wait_for()
        page.wait_for_timeout(700)
        report["browser_version"] = browser.version
        report["canvas_count_initial"] = page.locator("canvas").count()
        if report["canvas_count_initial"]:
            page.locator("canvas").first.evaluate("element => element.dataset.labIdentity='initial-canvas'")
        page.get_by_role("button",name="Editor",exact=True).click()
        page.get_by_role("button",name="Gen Clustered (16)",exact=True).click()
        page.get_by_label("Algorithm",exact=False).select_option("hybrid_aco")
        page.get_by_label("Ants (1–100)",exact=True).fill("4")
        page.get_by_label("Iters (1–500)",exact=True).fill("6")
        alpha = page.get_by_label("alpha (locked)",exact=True)
        check("Hybrid ACS alpha is locked at one",alpha.is_disabled() and alpha.input_value()=="1")
        if report["canvas_count_initial"]:
            check("Editor and generator preserve the same canvas element",page.locator("canvas[data-lab-identity='initial-canvas']").count()==1)
        else:
            report["canvas_identity_check"] = "unavailable: no WebGL canvas in this browser configuration"
        with page.expect_response(lambda response:response.request.method=="POST" and response.url==f"{API}/runs") as pending:
            page.get_by_role("button",name="Run Live Solve",exact=True).click()
        created = pending.value
        body = created.json()
        rid = body["run_id"]
        report["own_run_ids"].append(rid)
        report["generated_post_status"] = created.status
        post = created.request.post_data_json
        report["generated_request"] = post
        check("Generated clustered scenario POST accepted",created.status==202)
        instance = post["instance"]
        check("Generator depot ID matches node zero",instance["depot_id"]==instance["nodes"][0]["original_id"])
        check("Generator contains exactly sixteen customers",len(instance["nodes"])==17)
        check("Scenario editor stays locked during live solve",page.get_by_role("button",name="Gen Clustered (16)",exact=True).is_disabled())
        check("Offline trace loader stays locked during live solve",page.get_by_label("Load Embedded Verified Trace (Works Offline)",exact=False).is_disabled())
        solved = result_for(context.request,rid)
        report["generated_result"] = solved
        check("Generated live solve returns an independently validated result",solved["status"]=="feasible" and solved["validation"]["valid"] and solved["best_solution"] is not None)
        page.get_by_role("button",name="Run Live Solve",exact=True).wait_for(state="visible")
        page.wait_for_function("() => [...document.querySelectorAll('button')].some(button => button.textContent.trim()==='Run Live Solve' && !button.disabled)")
        check("Live stream result reached frontend",page.get_by_text("Validated incumbent",exact=True).count()>0)
        page.get_by_role("button",name="Routes",exact=True).click()
        check("Routes inspector has a route identifier",page.get_by_text("R1 (Solid)",exact=True).count()==1)
        shot(page,"generated_solve_routes")
        with page.expect_download() as pending_download:
            page.get_by_role("button",name="JSON",exact=True).click()
        trace_path = DOWNLOADS/"generated_trace.json"
        pending_download.value.save_as(trace_path)
        bundle = json.loads(trace_path.read_text())
        check("JSON export contains instance config result and recorded events",bundle["schema_version"]=="1.0" and len(bundle["events"])>0 and bundle["config"]["instance_id"]==instance["id"] and bundle["result"]["run_id"]==rid)
        with page.expect_download() as pending_download:
            page.get_by_role("button",name="Result JSON",exact=True).click()
        result_path = DOWNLOADS/"generated_result.json"
        pending_download.value.save_as(result_path)
        instance_path = DOWNLOADS/"generated_instance.json"
        instance_path.write_text(json.dumps(bundle["instance"],indent=2),encoding="utf-8")
        command = [sys.executable,"-m","solver.cli","validate","--instance",str(instance_path),"--solution",str(result_path)]
        proc = subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
        report["result_json_cli"] = {"command":command,"exit_code":proc.returncode,"stdout":proc.stdout,"stderr":proc.stderr}
        check("Result JSON independently validates through existing CLI",proc.returncode==0 and json.loads(proc.stdout)["validation"]["valid"])
        page.get_by_role("button",name="Editor",exact=True).click()
        with page.expect_file_chooser() as chooser:
            page.get_by_role("button",name="Import Instance JSON",exact=True).click()
        chooser.value.set_files(trace_path)
        page.wait_for_timeout(300)
        check("Complete exported trace imports without alert",page.get_by_role("alert").count()==0)
        invalid_path = DOWNLOADS/"invalid_instance.json"
        invalid_path.write_text(json.dumps({"nodes":[],"capacity":0}),encoding="utf-8")
        with page.expect_file_chooser() as chooser:
            page.get_by_role("button",name="Import Instance JSON",exact=True).click()
        chooser.value.set_files(invalid_path)
        page.get_by_role("alert").wait_for()
        check("Malformed import is rejected while the application remains rendered","Invalid instance JSON" in page.get_by_role("alert").inner_text() and page.get_by_role("heading",name="Routing laboratory",exact=True).count()==1)
        shot(page,"invalid_import_rejected")
        page.get_by_role("button",name="Compare",exact=True).click()
        check("Comparison selectors are available",page.get_by_label("Run A",exact=False).count()==1 and page.get_by_label("Run B",exact=False).count()==1)
        page.get_by_label("Run A",exact=False).select_option(rid)
        check("Different problem definitions suppress the shared comparison chart",page.get_by_text("Different problem definitions.",exact=False).count()==1 and page.get_by_role("img",name="Side-by-Side Convergence",exact=True).count()==0)
        page.get_by_label("Run B",exact=False).select_option(rid)
        check("Identical problem definitions allow a shared comparison chart",page.get_by_role("img",name="Side-by-Side Convergence",exact=True).count()==1 and page.get_by_text("Different problem definitions.",exact=False).count()==0)
        page.get_by_role("button",name="Nodes",exact=True).click()
        node_select = page.get_by_label("Pick Node (Keyboard Accessible)",exact=False)
        node_select.focus()
        node_select.press("ArrowDown")
        node_select.press("ArrowDown")
        node_select.press("Enter")
        check("Keyboard node selector updates selected node",node_select.input_value()!="")
        page.get_by_label("Benchmark / Synthetic Instance",exact=False).select_option("A-n32-k5")
        page.wait_for_timeout(300)
        page.get_by_label("Ants (1–100)",exact=True).fill("64")
        page.get_by_label("Iters (1–500)",exact=True).fill("500")
        with page.expect_response(lambda response:response.request.method=="POST" and response.url==f"{API}/runs") as pending:
            page.get_by_role("button",name="Run Live Solve",exact=True).click()
        response = pending.value
        long_rid = response.json()["run_id"]
        report["own_run_ids"].append(long_rid)
        with page.expect_response(lambda item:item.request.method=="POST" and item.url==f"{API}/runs/{long_rid}/cancel") as pending:
            page.get_by_role("button",name="Cancel",exact=True).click()
        report["cancel_response"] = {"http_status":pending.value.status,"body":pending.value.json()}
        cancelled = result_for(context.request,long_rid)
        report["cancelled_result"] = cancelled
        check("Own long run cancellation reaches a terminal result",cancelled["status"]=="cancelled")
        page.wait_for_function("() => [...document.querySelectorAll('button')].some(button => button.textContent.trim()==='Run Live Solve' && !button.disabled)")
        check("Controls unlock after cancellation",not page.get_by_label("Benchmark / Synthetic Instance",exact=False).is_disabled())
        shot(page,"cancelled_own_long_run")
        report["horizontal_overflow"] = page.evaluate("() => ({scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth})")
        check("Lab document has no horizontal overflow at1440",report["horizontal_overflow"]["scroll"]<=report["horizontal_overflow"]["client"])
        check("No page errors occurred",not report["page_errors"])
        report["status"] = "complete"
        save()
        context.close()
        browser.close()
    print(json.dumps({"status":report["status"],"checks":len(report["checks"]),"console_errors":len(report["console_errors"]),"page_errors":len(report["page_errors"]),"failed_requests":len(report["failed_requests"]),"own_run_ids":report["own_run_ids"]},indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        report["status"] = "failed"
        report["exception"] = f"{type(exc).__name__}: {exc}"
        save()
        raise
