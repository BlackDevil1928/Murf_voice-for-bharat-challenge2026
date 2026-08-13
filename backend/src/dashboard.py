from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import db
import os

app = FastAPI()

@app.get("/")
def get_dashboard():
    html_path = os.path.join(os.path.dirname(__file__), "dashboard.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/api/stats")
def get_stats():
    calls = db.get_call_analytics()
    total = len(calls)
    successful = sum(1 for c in calls if c["outcome"] == "Success")
    failed = total - successful
    success_rate = round((successful / total * 100), 1) if total > 0 else 0
    
    failure_types = {}
    for c in calls:
        if c["outcome"] == "Failed" and c["failure_type"]:
            ft = c["failure_type"]
            failure_types[ft] = failure_types.get(ft, 0) + 1
            
    return {
        "total": total,
        "successful": successful,
        "failed": failed,
        "success_rate": success_rate,
        "failure_types": failure_types,
        "recent_calls": calls[:10]
    }

if __name__ == "__main__":
    import uvicorn
    # Initialize DB in case it hasn't been
    db.init_db()
    print("Starting Dashboard at http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
