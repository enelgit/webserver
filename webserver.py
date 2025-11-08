#!/usr/bin/env python3
"""
FastAPI web service - Converted from Perl
Version with Odoo 10 support
"""

import re
import subprocess
import signal
from typing import Optional
from fastapi import FastAPI, Request, Form
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI(title="Maintenance Web Server", version="1.0.0")

# Configure CORS to allow all origins (like the original Perl service)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Origin", "X-Requested-With", "Content-Type", "Accept", "X-Debug-Mode"],
)

# Configuration
PORT = 8069
MAINTENANCE_DIR = "/opt/maintenance"
LOG_FILE = "/tmp/writeaena.log"


def kill_scale_processes():
    """Kill any existing scale.pl processes"""
    try:
        # Find scale.pl processes
        ps_cmd = f"/bin/ps ax | /bin/grep {MAINTENANCE_DIR}/scale.pl | /bin/grep -v grep | /usr/bin/awk '{{print $1}}'"
        result = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True)
        pids = result.stdout.strip().split('\n')
        
        # Kill each process
        for pid in pids:
            if pid:
                try:
                    subprocess.run(["kill", "-9", pid], check=False)
                except Exception:
                    pass
    except Exception:
        pass


@app.get("/weighting_read_kg")
async def weighting_read_kg(jsonp: Optional[str] = None):
    """Read weight from scale in kg with JSONP callback support"""
    # Kill any existing scale processes
    kill_scale_processes()
    
    # Read weight from scale
    try:
        result = subprocess.run(
            [f"{MAINTENANCE_DIR}/scale.pl"],
            capture_output=True,
            text=True,
            timeout=10
        )
        peso = result.stdout.strip()
        if not peso:
            peso = "0.000"
    except Exception:
        peso = "0.000"
    
    # Return JSONP or JSON
    if jsonp:
        content = f'{jsonp}({{"result": {peso}}})'
        return Response(content=content, media_type="application/json")
    else:
        return JSONResponse({"result": float(peso)})


@app.get("/weighting_{path:path}")
async def weighting_generic_get(path: str):
    """Generic weighting endpoint - GET"""
    return JSONResponse({})


@app.post("/weighting_{path:path}")
async def weighting_generic_post(path: str):
    """Generic weighting endpoint - POST"""
    return JSONResponse({})


@app.post("/savia")
async def savia(request: Request):
    """Write to Aena system"""
    body = await request.body()
    post_data = body.decode('utf-8')
    
    try:
        subprocess.run(
            [f"{MAINTENANCE_DIR}/writeAena.pl", post_data],
            check=False,
            timeout=30
        )
    except Exception:
        pass
    
    return PlainTextResponse("")


@app.post("/open_cashbox")
async def open_cashbox():
    """Open cash drawer"""
    try:
        subprocess.run(
            [f"{MAINTENANCE_DIR}/opendrawer.sh"],
            check=False,
            timeout=10
        )
    except Exception:
        pass
    
    return JSONResponse({})


@app.get("/codnac")
async def codnac(tecleo: Optional[str] = None):
    """Country code lookup"""
    try:
        result = subprocess.run(
            [f"{MAINTENANCE_DIR}/codnac.pl", tecleo or ""],
            capture_output=True,
            text=True,
            timeout=10
        )
        country = result.stdout
    except Exception:
        country = ""
    
    return PlainTextResponse(country)


@app.get("/manager")
async def manager(action: Optional[str] = None, nombre: Optional[str] = None, valor: Optional[str] = None):
    """Manager operations"""
    try:
        cmd = [f"{MAINTENANCE_DIR}/saviaManager.cgi"]
        if action:
            cmd.append(action)
        if nombre:
            cmd.append(nombre)
        if valor:
            cmd.append(valor)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        output = result.stdout
    except Exception:
        output = ""
    
    return Response(content=output)


@app.get("/ticket")
async def ticket(action: Optional[str] = None, database: Optional[str] = None, nombre: Optional[str] = None):
    """Ticket operations"""
    try:
        cmd = [f"{MAINTENANCE_DIR}/ticket.pl"]
        if action:
            cmd.append(action)
        if database:
            cmd.append(database)
        if nombre:
            cmd.append(nombre)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        output = result.stdout
    except Exception:
        output = ""
    
    return PlainTextResponse(output)


@app.get("/datafono")
async def datafono(
    action: Optional[str] = None,
    cantidad: Optional[str] = None,
    database: Optional[str] = None,
    ticket: Optional[str] = None
):
    """Payment terminal (datafono) operations"""
    try:
        cmd = [f"{MAINTENANCE_DIR}/tcpserver.pl"]
        if action:
            cmd.append(action)
        if cantidad:
            cmd.append(cantidad)
        if database:
            cmd.append(database)
        if ticket:
            cmd.append(ticket)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        output = result.stdout
    except Exception:
        output = ""
    
    return PlainTextResponse(output)


@app.get("/backupTransacciones")
async def backup_transacciones():
    """Backup transactions"""
    try:
        result = subprocess.run(
            [f"{MAINTENANCE_DIR}/backupTransacciones.sh"],
            capture_output=True,
            text=True,
            timeout=120
        )
        output = result.stdout
    except Exception:
        output = ""
    
    return PlainTextResponse(output)


@app.get("/hello")
async def hello():
    """Simple ping endpoint"""
    return PlainTextResponse("ping")


@app.post("/handshake")
async def handshake(request: Request):
    """JSON-RPC handshake"""
    body = await request.body()
    content = body.decode('utf-8')
    
    # Extract ID from JSON-RPC request
    json_id = 1  # default
    id_match = re.search(r'"id"[:\s]*(\d+)', content)
    if id_match:
        json_id = int(id_match.group(1))
    
    return JSONResponse({
        "result": True,
        "id": json_id,
        "jsonrpc": "2.0"
    })


@app.post("/status_json")
async def status_json(request: Request):
    """Return status of peripherals (scanner, scale, printer)"""
    body = await request.body()
    content = body.decode('utf-8')
    
    # Extract ID from JSON-RPC request
    json_id = 1  # default
    id_match = re.search(r'"id"[:\s]*(\d+)', content)
    if id_match:
        json_id = int(id_match.group(1))
    
    return JSONResponse({
        "result": {
            "scanner": {
                "status": "disconnected",
                "messages": []
            },
            "scale": {
                "status": "connected",
                "messages": []
            },
            "escpos": {
                "status": "disconnected",
                "messages": ["Printer Not Found"]
            }
        },
        "id": json_id,
        "jsonrpc": "2.0"
    })


@app.post("/scale_read")
async def scale_read(request: Request):
    """Read scale with JSON-RPC format"""
    body = await request.body()
    content = body.decode('utf-8')
    
    # Extract ID from JSON-RPC request
    json_id = 1  # default
    id_match = re.search(r'"id"[:\s]*(\d+)', content)
    if id_match:
        json_id = int(id_match.group(1))
    
    # Kill any existing scale processes
    kill_scale_processes()
    
    # Read weight from scale
    try:
        result = subprocess.run(
            [f"{MAINTENANCE_DIR}/scale.pl"],
            capture_output=True,
            text=True,
            timeout=10
        )
        peso = result.stdout.strip()
        if not peso:
            peso = "0.000"
    except Exception:
        peso = "0.000"
    
    return JSONResponse({
        "result": {
            "weight": float(peso) if peso else 0.000,
            "unit": "kg",
            "info": "ok"
        },
        "id": json_id,
        "jsonrpc": "2.0"
    })


# Hardware proxy endpoints (with /hw_proxy/ prefix for Odoo compatibility)
@app.get("/hw_proxy/hello")
async def hw_proxy_hello():
    """Simple ping endpoint with hw_proxy prefix"""
    return PlainTextResponse("ping")


@app.post("/hw_proxy/handshake")
async def hw_proxy_handshake(request: Request):
    """JSON-RPC handshake with hw_proxy prefix"""
    return await handshake(request)


@app.post("/hw_proxy/status_json")
async def hw_proxy_status_json(request: Request):
    """Return status of peripherals with hw_proxy prefix"""
    return await status_json(request)


@app.post("/hw_proxy/scale_read")
async def hw_proxy_scale_read(request: Request):
    """Read scale with JSON-RPC format with hw_proxy prefix"""
    return await scale_read(request)


@app.get("/hw_proxy/weighting_read_kg")
async def hw_proxy_weighting_read_kg(jsonp: Optional[str] = None):
    """Read weight from scale with hw_proxy prefix"""
    return await weighting_read_kg(jsonp)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=PORT)
