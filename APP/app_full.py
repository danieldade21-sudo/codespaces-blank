import json
from http.server import BaseHTTPRequestHandler, HTTPServer

try:
    from flask import Flask, Response  # type: ignore[import-not-found]
except ModuleNotFoundError:
    class Response:
        def __init__(self, body, mimetype=None, status=200):
            self.body = body if isinstance(body, (bytes, bytearray)) else str(body).encode("utf-8")
            self.mimetype = mimetype or "text/plain; charset=utf-8"
            self.status = status

    class Flask:
        def __init__(self, name):
            self.name = name
            self.routes = {}
            self._server = None

        def route(self, rule, **_kwargs):
            def decorator(func):
                self.routes[rule] = func
                return func
            return decorator

        def run(self, host="127.0.0.1", port=5000, debug=False):
            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    path = self.path.split("?", 1)[0]
                    func = self.server.app.routes.get(path)
                    if func is None:
                        self.send_response(404)
                        self.end_headers()
                        self.wfile.write(b"Not Found")
                        return

                    result = func()
                    if isinstance(result, Response):
                        body = result.body
                        status = result.status
                        content_type = result.mimetype
                    elif isinstance(result, dict):
                        body = json.dumps(result).encode("utf-8")
                        status = 200
                        content_type = "application/json; charset=utf-8"
                    else:
                        body = str(result).encode("utf-8")
                        status = 200
                        content_type = "text/plain; charset=utf-8"

                    self.send_response(status)
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

                def log_message(self, _format, *args):
                    return

            httpd = HTTPServer((host, port), Handler)
            httpd.app = self
            self._server = httpd
            httpd.serve_forever()


app = Flask(__name__)

HTML_PAGE = r"""
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Analizador de Inventario en Python</title>
<script src="https://cdn.tailwindcss.com"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700;800;900&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
<style>
:root{--bg:#0a0f1a;--bg2:#111827;--card:#151d2e;--card2:#1a2540;--border:#1e2d4a;--fg:#e8ecf4;--muted:#6b7a94;--accent:#00d68f;--accent2:#00b377;--warn:#f59e0b;--danger:#ef4444;--info:#38bdf8;--purple:#a78bfa;--table-header-h:52px;--table-row-h:44px}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'DM Sans',sans-serif;background:var(--bg);color:var(--fg);min-height:100vh;overflow-x:hidden}
.bg-grid{position:fixed;inset:0;z-index:0;background-image:radial-gradient(ellipse 600px 400px at 20% 10%,rgba(0,214,143,.05),transparent),radial-gradient(ellipse 500px 500px at 80% 80%,rgba(56,189,248,.03),transparent),linear-gradient(rgba(30,45,74,.25) 1px,transparent 1px),linear-gradient(90deg,rgba(30,45,74,.25) 1px,transparent 1px);background-size:100% 100%,100% 100%,40px 40px,40px 40px}
.content{position:relative;z-index:1}
::-webkit-scrollbar{width:5px;height:5px}::-webkit-scrollbar-track{background:var(--bg2)}::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}::-webkit-scrollbar-thumb:hover{background:var(--muted)}
.inv-table{width:100%;border-collapse:collapse;border-spacing:0;font-size:12px}
.inv-table thead th{background:var(--card2);color:var(--accent);font-family:'Space Grotesk',sans-serif;font-weight:600;font-size:9.5px;text-transform:uppercase;letter-spacing:.04em;padding:10px 6px;border-bottom:2px solid var(--accent);text-align:center;position:sticky;top:0;z-index:10;white-space:nowrap;min-width:84px;user-select:none}
.inv-table thead th.th-img{min-width:48px;border-radius:8px 0 0 0;padding-left:6px}
.inv-table thead th.th-num{min-width:32px}
.inv-table tbody td{padding:3px 4px;border-bottom:1px solid var(--border);text-align:center;vertical-align:middle;transition:background .15s}
.inv-table tbody tr:hover td{background:rgba(0,214,143,.035)}
.inv-table tbody tr.row-total td{background:var(--card2);font-weight:700;font-family:'Space Grotesk',sans-serif;color:var(--accent);border-top:2px solid var(--accent);border-bottom:none;padding:10px 6px;font-size:13px;min-height:54px}
.inv-table tbody tr.row-total td:first-child{border-radius:0 0 0 8px}
.inv-table tbody tr.row-total td:last-child{border-radius:0 0 8px 0}
.cell-input{background:transparent;border:1px solid transparent;color:var(--fg);text-align:center;width:100%;padding:7px 3px;border-radius:4px;font-family:'DM Sans',sans-serif;font-size:12px;transition:border-color .2s,background .2s,box-shadow .2s;outline:none}
.cell-input:hover{border-color:var(--border);background:rgba(255,255,255,.015)}
.cell-input:focus{border-color:var(--accent);background:rgba(0,214,143,.04);box-shadow:0 0 0 2px rgba(0,214,143,.08)}
.cell-input.input-name{text-align:left;padding-left:8px;font-weight:500;min-width:150px}
.cell-calc{color:var(--muted);font-variant-numeric:tabular-nums;padding:7px 3px;font-size:12px;transition:color .15s;display:inline-flex;align-items:center;justify-content:center;width:100%;line-height:1.2;min-height:34px}
.cell-calc.has-val{color:var(--fg)}.cell-calc.positive{color:var(--accent)}.cell-calc.negative{color:var(--danger)}
.cell-calc.col-subtotal-gan{color:var(--info);font-weight:700}
.cell-calc.col-invPrimaria{color:var(--purple);font-weight:700}
.cell-calc.col-invTotal{color:var(--info);font-weight:700}
.cell-calc.col-retornoBruto{color:var(--warn);font-weight:700}
.cell-calc.col-gananciaBruta{color:var(--danger);font-weight:700}
.inv-table tbody td.col-subtotal-gan{background:rgba(56,189,248,.12);border-bottom-color:transparent}
.inv-table tbody td.col-invPrimaria{background:rgba(167,139,250,.12);border-bottom-color:transparent}
.inv-table tbody td.col-invTotal{background:rgba(56,189,248,.12);border-bottom-color:transparent}
.inv-table tbody td.col-retornoBruto{background:rgba(245,158,11,.12);border-bottom-color:transparent}
.inv-table tbody td.col-gananciaBruta{background:rgba(239,68,68,.12);border-bottom-color:transparent}
.inv-table thead th.col-subtotal-gan{color:var(--info);background:rgba(56,189,248,.12)}
.inv-table thead th.col-invPrimaria{color:var(--purple);background:rgba(167,139,250,.12)}
.inv-table thead th.col-invTotal{color:var(--info);background:rgba(56,189,248,.12)}
.inv-table thead th.col-retornoBruto{color:var(--warn);background:rgba(245,158,11,.12)}
.inv-table thead th.col-gananciaBruta{color:var(--danger);background:rgba(239,68,68,.12)}
.total-value{color:var(--accent);font-size:13px;font-weight:700;font-variant-numeric:tabular-nums;display:block;width:100%;line-height:1.2;text-align:center;margin-top:auto}
.total-value.col-subtotal-gan{color:var(--info);background:rgba(56,189,248,.12)}
.total-value.col-invPrimaria{color:var(--purple);background:rgba(167,139,250,.12)}
.total-value.col-invTotal{color:var(--info);background:rgba(56,189,248,.12)}
.total-value.col-retornoBruto{color:var(--warn);background:rgba(245,158,11,.12)}
.total-value.col-gananciaBruta{color:var(--danger);background:rgba(239,68,68,.12)}
.total-label{display:block;font-size:10px;color:var(--muted);line-height:1.2;text-align:center;text-transform:uppercase;letter-spacing:.05em;min-height:18px;white-space:normal;margin-bottom:4px}
.row-num{color:var(--muted);font-size:10px;font-variant-numeric:tabular-nums;font-weight:600}
.img-cell{width:40px;height:40px;border-radius:6px;border:1.5px dashed var(--border);overflow:hidden;position:relative;cursor:pointer;transition:border-color .2s,transform .15s,box-shadow .2s;flex-shrink:0;background:var(--bg2);display:flex;align-items:center;justify-content:center;margin:0 auto}
.img-cell:hover{border-color:var(--accent);transform:scale(1.08);box-shadow:0 4px 16px rgba(0,0,0,.3)}
.img-cell img{width:100%;height:100%;object-fit:cover;display:block}
.img-cell .img-icon{color:var(--muted);font-size:13px;transition:color .15s}
.img-cell:hover .img-icon{color:var(--accent)}
.img-cell .img-remove{position:absolute;top:-4px;right:-4px;width:16px;height:16px;border-radius:50%;background:var(--danger);color:#fff;font-size:8px;border:none;cursor:pointer;display:none;align-items:center;justify-content:center;line-height:1;padding:0;z-index:2;transition:transform .15s}
.img-cell:hover .img-remove{display:flex}
.img-cell .img-remove:hover{transform:scale(1.2)}
.btn{display:inline-flex;align-items:center;gap:6px;padding:7px 14px;border-radius:7px;font-family:'DM Sans',sans-serif;font-weight:600;font-size:11px;border:none;cursor:pointer;transition:all .2s cubic-bezier(.4,0,.2,1);text-decoration:none;white-space:nowrap}
.btn:active{transform:scale(.96)}
.btn-accent{background:var(--accent);color:var(--bg)}.btn-accent:hover{background:var(--accent2);transform:translateY(-1px);box-shadow:0 4px 18px rgba(0,214,143,.25)}
.btn-outline{background:transparent;color:var(--fg);border:1px solid var(--border)}.btn-outline:hover{border-color:var(--accent);color:var(--accent);background:rgba(0,214,143,.04)}
.btn-danger{background:rgba(239,68,68,.08);color:var(--danger);border:1px solid rgba(239,68,68,.15)}.btn-danger:hover{background:rgba(239,68,68,.15);transform:translateY(-1px)}
.btn-sm{padding:5px 10px;font-size:10px}
.btn-icon{width:28px;height:28px;padding:0;display:inline-flex;align-items:center;justify-content:center;border-radius:6px;border:1px solid var(--border);background:transparent;color:var(--muted);cursor:pointer;transition:all .2s cubic-bezier(.4,0,.2,1);font-size:10px;flex-shrink:0}
.btn-icon:hover{border-color:var(--danger);color:var(--danger);background:rgba(239,68,68,.06)}
.btn-icon:active{transform:scale(.9)}
.btn-icon.btn-icon-accent:hover{border-color:var(--accent);color:var(--accent);background:rgba(0,214,143,.06)}
.btn-icon.btn-icon-warn:hover{border-color:var(--warn);color:var(--warn);background:rgba(245,158,11,.08)}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px}
.card-header{padding:12px 16px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.card-title{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:13px;color:var(--fg);display:flex;align-items:center;gap:8px}
.card-title i{color:var(--accent);font-size:12px}
.card-body{padding:16px}
.kpi{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 16px;transition:all .25s cubic-bezier(.4,0,.2,1);position:relative;overflow:hidden}
.kpi::before{content:'';position:absolute;top:0;left:0;width:3px;height:100%;border-radius:0 3px 3px 0}
.kpi.k1{background:rgba(167,139,250,.18);border-color:rgba(167,139,250,.3)}
.kpi.k2{background:rgba(56,189,248,.18);border-color:rgba(56,189,248,.3)}
.kpi.k3{background:rgba(245,158,11,.18);border-color:rgba(245,158,11,.3)}
.kpi.k4{background:rgba(239,68,68,.18);border-color:rgba(239,68,68,.3)}
.kpi.k5{background:rgba(0,214,143,.18);border-color:rgba(0,214,143,.3)}
.kpi.k1::before{background:var(--purple)}.kpi.k2::before{background:var(--info)}.kpi.k3::before{background:var(--warn)}.kpi.k4::before{background:var(--danger)}.kpi.k5::before{background:var(--accent)}
.kpi:hover{border-color:rgba(0,214,143,.25);transform:translateY(-2px);box-shadow:0 6px 24px rgba(0,0,0,.25)}
.kpi-label{font-size:9px;text-transform:uppercase;letter-spacing:.05em;margin-bottom:3px;font-weight:500;color:#fff;text-shadow:0 0 2px rgba(0,0,0,0.6),-0.5px -0.5px 0 rgba(0,0,0,0.4),0.5px -0.5px 0 rgba(0,0,0,0.4),-0.5px 0.5px 0 rgba(0,0,0,0.4),0.5px 0.5px 0 rgba(0,0,0,0.4)}
.kpi-value{font-family:'Space Grotesk',sans-serif;font-size:18px;font-weight:700;font-variant-numeric:tabular-nums;transition:color .3s;color:#fff;text-shadow:0 0 3px rgba(0,0,0,0.7),-1px -1px 0 rgba(0,0,0,0.5),1px -1px 0 rgba(0,0,0,0.5),-1px 1px 0 rgba(0,0,0,0.5),1px 1px 0 rgba(0,0,0,0.5)}
.kpi{box-shadow:0 4px 16px rgba(0,0,0,.3)}
.tab-btn{padding:7px 14px;border-radius:8px 8px 0 0;font-family:'DM Sans',sans-serif;font-weight:600;font-size:11px;border:1px solid var(--border);border-bottom:none;background:var(--bg2);color:var(--muted);cursor:pointer;transition:all .2s cubic-bezier(.4,0,.2,1);position:relative;display:inline-flex;align-items:center;gap:7px}
.tab-btn:hover{color:var(--fg);background:var(--card);transform:translateY(-1px)}
.tab-btn:active{transform:scale(.97)}
.tab-btn.active{background:var(--card);color:var(--accent);border-color:var(--accent)}
.tab-btn.active::after{content:'';position:absolute;bottom:-1px;left:0;right:0;height:2px;background:var(--card)}
.tab-remove{width:16px;height:16px;border-radius:50%;background:rgba(239,68,68,.12);color:var(--danger);font-size:8px;border:none;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;transition:all .15s;padding:0;line-height:1}
.tab-remove:hover{background:var(--danger);color:#fff;transform:scale(1.15)}
.part-table{width:100%;border-collapse:collapse;font-size:12px}
.part-table th{text-align:left;padding:8px 10px;font-family:'Space Grotesk',sans-serif;font-weight:600;font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);border-bottom:1px solid var(--border)}
.part-table td{padding:7px 8px;border-bottom:1px solid var(--border);font-variant-numeric:tabular-nums;vertical-align:middle}
.part-table tr:last-child td{border-bottom:none}
.part-name-input{background:transparent;border:1px solid transparent;color:var(--fg);padding:4px 6px;border-radius:4px;font-size:12px;font-weight:600;width:100%;outline:none;transition:border-color .2s;font-family:'DM Sans',sans-serif}
.part-name-input:hover{border-color:var(--border)}
.part-name-input:focus{border-color:var(--accent);background:rgba(0,214,143,.04)}
.part-pct-wrap{display:flex;align-items:center;gap:2px}
.part-pct-input{background:transparent;border:1px solid transparent;color:var(--fg);padding:4px 2px 4px 6px;border-radius:4px;font-size:12px;font-weight:600;width:52px;outline:none;text-align:right;transition:border-color .2s;font-family:'DM Sans',sans-serif;font-variant-numeric:tabular-nums}
.part-pct-input:hover{border-color:var(--border)}
.part-pct-input:focus{border-color:var(--accent);background:rgba(0,214,143,.04)}
.part-pct-sym{color:var(--muted);font-size:12px;font-weight:600}
.part-color{width:10px;height:10px;border-radius:50%;flex-shrink:0}
.table-wrap{overflow-x:auto;max-height:calc(var(--table-header-h) + (var(--table-row-h) * 8));overflow-y:auto}
.float-panel{position:fixed;background:var(--card2);border:1px solid var(--border);border-radius:10px;padding:16px;box-shadow:0 16px 50px rgba(0,0,0,.6);display:none;z-index:99999;animation:menuIn .2s ease}
.float-panel.open{display:block}
@keyframes menuIn{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:translateY(0)}}
.settings-dropdown{position:relative}
.settings-menu-inner{min-width:240px}
.settings-menu-inner .color-row{display:flex;align-items:center;gap:8px;margin-bottom:10px}
.settings-menu-inner .color-row input[type="color"]{width:32px;height:26px;border:1px solid var(--border);border-radius:5px;background:transparent;cursor:pointer;padding:2px;transition:border-color .15s}
.settings-menu-inner .color-row input[type="color"]:hover{border-color:var(--accent)}
.settings-menu-inner .color-row span{font-size:11px;color:var(--fg)}
.pct-panel-inner{min-width:280px}
.pct-panel-title{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:12px;color:var(--fg);margin-bottom:12px;display:flex;align-items:center;gap:7px}
.pct-panel-title i{color:var(--warn);font-size:11px}
.pct-row{display:flex;align-items:center;gap:8px;margin-bottom:10px}
.pct-row label{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.03em;font-weight:500;min-width:120px;flex-shrink:0}
.pct-row input{background:var(--bg);border:1px solid var(--border);color:var(--fg);padding:5px 8px;border-radius:5px;font-size:12px;width:70px;outline:none;text-align:right;transition:border-color .2s;font-family:'DM Sans',sans-serif;font-variant-numeric:tabular-nums}
.pct-row input:focus{border-color:var(--warn);box-shadow:0 0 0 2px rgba(245,158,11,.1)}
.pct-row span{color:var(--muted);font-size:11px;font-weight:600;flex-shrink:0}
.pct-sep{height:1px;background:var(--border);margin:10px 0}
.toast{position:fixed;bottom:20px;right:20px;background:var(--card2);border:1px solid var(--accent);color:var(--accent);padding:9px 16px;border-radius:8px;font-size:11px;font-weight:500;display:flex;align-items:center;gap:8px;z-index:999999;transform:translateY(80px);opacity:0;transition:all .3s cubic-bezier(.4,0,.2,1);box-shadow:0 6px 24px rgba(0,0,0,.4)}
.toast.show{transform:translateY(0);opacity:1}
@media(max-width:768px){.kpi-value{font-size:15px}.inv-table{font-size:10px}.cell-input{font-size:10px;padding:5px 2px}.inv-table thead th{padding:8px 4px;font-size:8.5px}.img-cell{width:32px;height:32px}.pct-row label{min-width:100px;font-size:9px}.pct-panel-inner{min-width:250px}}
</style>
</head>
<body>
<div class="bg-grid"></div>
<div class="content">
<header class="border-b border-[var(--border)] bg-[var(--bg)]/80 backdrop-blur-md sticky top-0 z-50">
<div class="max-w-[1600px] mx-auto px-4 py-3 flex items-center justify-between">
<div class="flex items-center gap-3">
<div class="w-8 h-8 rounded-lg bg-[var(--accent)]" style="display:flex;align-items:center;justify-content:center"><i class="fas fa-chart-line text-[var(--bg)] text-sm"></i></div>
<div><h1 class="text-sm font-bold" style="font-family:'Space Grotesk',sans-serif">Analizador de Inventario</h1><p class="text-[9px] text-[var(--muted)]">Multiples envios con costos desglosados</p></div>
</div>
<div class="settings-dropdown">
<button class="btn-icon btn-icon-accent" id="settingsBtn" onclick="toggleSettings()" title="Ajustes"><i class="fas fa-cog"></i></button>
</div>
</div>
</header>
<main class="max-w-[1600px] mx-auto px-4 py-5">
<section class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3 mb-5">
<div class="kpi k1 fade-up fade-up-1"><div class="kpi-label">Inversión Primaria Total</div><div class="kpi-value" id="kpi-invP">$0.00</div></div>
<div class="kpi k2 fade-up fade-up-2"><div class="kpi-label">Inversión Total</div><div class="kpi-value" id="kpi-invT">$0.00</div></div>
<div class="kpi k3 fade-up fade-up-3"><div class="kpi-label">Retorno Bruto Total</div><div class="kpi-value" id="kpi-ret">$0.00</div></div>
<div class="kpi k4 fade-up fade-up-4"><div class="kpi-label">Ganancia Bruta Total</div><div class="kpi-value" id="kpi-gan">$0.00</div></div>
<div class="kpi k5 fade-up fade-up-5 col-span-2 md:col-span-1"><div class="kpi-label">Margen Promedio</div><div class="kpi-value" id="kpi-mar">0.00%</div></div>
</section>
<div class="card mb-5 fade-up fade-up-3" style="border-radius:12px">
<div class="card-header" style="padding-bottom:0;border-bottom:none;border-radius:12px 12px 0 0">
<div style="display:flex;gap:10px;align-items:center">
<div class="top-controls" style="display:flex;align-items:center;gap:8px">
<button class="btn btn-accent btn-sm" onclick="addRow()" title="Agregar fila"><i class="fas fa-plus"></i></button>
<button class="btn btn-danger btn-sm" onclick="removeLastRow()" title="Quitar fila"><i class="fas fa-minus"></i></button>
</div>
<div id="tabsContainer" style="display:flex;gap:3px;flex-wrap:wrap;align-items:flex-end"></div>
</div>
<button class="btn-icon btn-icon-warn" id="pctBtn" onclick="togglePctPanel()" title="Porcentajes del envio"><i class="fas fa-percent"></i></button>
</div>
<div class="table-wrap" id="tableWrap" tabindex="0" aria-label="Tabla de datos">
<table class="inv-table" id="invTable">
<thead id="tableHead"></thead>
<tbody id="tableBody"></tbody>
</table>
</div>
<div style="padding:10px 16px;border-top:1px solid var(--border);display:flex;gap:8px;justify-content:space-between;flex-wrap:wrap;align-items:center">
<div></div>
<div style="font-size:10px;color:var(--muted)"><i class="fas fa-camera" style="margin-right:4px"></i>Clic en cuadro de imagen para subir foto</div>
</div>
</div>
<section class="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-5">
<div class="card fade-up fade-up-5">
<div class="card-header" style="justify-content:space-between">
<span class="card-title"><i class="fas fa-user-tag"></i> Participacion</span>
<button class="btn-icon btn-icon-accent" onclick="addParticipant()" title="Agregar participante" style="width:24px;height:24px;font-size:9px"><i class="fas fa-plus"></i></button>
</div>
<div class="card-body" style="padding:12px 14px">
<div style="max-height:160px;overflow-y:auto;margin-bottom:12px">
<table class="part-table" id="partTable">
<thead><tr><th></th><th>Nombre</th><th style="text-align:right">Part.</th><th style="width:28px"></th></tr></thead>
<tbody id="partBody"></tbody>
</table>
</div>
<div style="height:180px;margin-top:8px"><canvas id="partChart"></canvas></div>
<div style="margin-top:10px">
<div id="partBars" style="height:8px;background:var(--bg2);border-radius:4px;overflow:hidden;display:flex"></div>
<div class="flex justify-between flex-wrap gap-2 mt-2" id="partLegend"></div>
</div>
</div>
</div>
</section>
</main>
</div>
<div class="float-panel pct-panel-inner" id="pctPanel">
<div class="pct-panel-title"><i class="fas fa-sliders-h"></i> Porcentajes - <span id="pctPanelName">Envio 1</span></div>
<div class="pct-row"><label>COSTOS OPERATIVOS</label><input type="text" inputmode="decimal" id="pctOperativos" value="7,00" oninput="updPct('operativos',this.value)"><span>%</span></div>
<div class="pct-row"><label>COSTO TIEMPO INVERSIÓN</label><input type="text" inputmode="decimal" id="pctCostoTiempo" value="15,00" oninput="updPct('costoTiempo',this.value)"><span>% × 5</span></div>
<div class="pct-row"><label>COSTOS DE VENTAS</label><input type="text" inputmode="decimal" id="pctVentas" value="7,00" oninput="updPct('ventas',this.value)"><span>%</span></div>
<div class="pct-row"><label>% GANANCIA</label><input type="text" inputmode="decimal" id="pctGanancia" value="20,00" oninput="updPct('ganancia',this.value)"><span>%</span></div>
<div class="pct-sep"></div>
<div class="pct-row"><label>SEGURO DE ENVIO</label><input type="text" inputmode="decimal" id="pctSeguro" value="5,00" oninput="updPct('seguro',this.value)"><span>%</span></div>
<div class="pct-row"><label>ARANCEL ESTIMADO</label><input type="text" inputmode="decimal" id="pctArancel" value="40,00" oninput="updPct('arancel',this.value)"><span>%</span></div>
</div>
<div class="float-panel settings-menu-inner" id="settingsMenu">
<div style="font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:12px;color:var(--fg);margin-bottom:12px;display:flex;align-items:center;gap:7px"><i class="fas fa-palette" style="color:var(--accent)"></i> Colores</div>
<div class="color-row"><input type="color" value="#00d68f" onchange="changeColor('--accent',this.value)"><span>Principal</span></div>
<div class="color-row"><input type="color" value="#0a0f1a" onchange="changeColor('--bg',this.value)"><span>Fondo</span></div>
<div class="color-row"><input type="color" value="#151d2e" onchange="changeColor('--card',this.value)"><span>Tarjetas</span></div>
<div class="color-row"><input type="color" value="#e8ecf4" onchange="changeColor('--fg',this.value)"><span>Texto</span></div>
<div class="color-row"><input type="color" value="#1a2540" onchange="changeColor('--card2',this.value)"><span>Encabezados</span></div>
<div class="color-row"><input type="color" value="#6b7a94" onchange="changeColor('--muted',this.value)"><span>Secundario</span></div>
<div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border)">
<div style="font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:12px;color:var(--fg);margin-bottom:10px;display:flex;align-items:center;gap:7px"><i class="fas fa-text-height" style="color:var(--accent)"></i> Tamaño Texto</div>
<div style="display:flex;gap:8px;align-items:center">
<button class="btn btn-outline btn-sm" onclick="decreaseTextSize()"><i class="fas fa-minus"></i></button>
<span id="fontSizeDisplay" style="font-size:11px;color:var(--muted);min-width:30px;text-align:center">100%</span>
<button class="btn btn-outline btn-sm" onclick="increaseTextSize()"><i class="fas fa-plus"></i></button>
</div>
</div>
<div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--border)">
<button class="btn btn-outline btn-sm" style="width:100%;justify-content:center" onclick="resetColors()"><i class="fas fa-undo"></i> Restaurar</button>
</div>
</div>
<div class="toast" id="toast"><i class="fas fa-check-circle"></i><span id="toastMsg"></span></div>
<input type="file" id="imgUploader" accept="image/*" style="display:none">
<script>
let shipments = [];
let activeShipment = 0;
let participants = [{name:'Daniel',pct:100}];
let partChart = null;
let imgTarget = null;
const PCOL = ['#00d68f','#38bdf8','#a78bfa','#f59e0b','#ef4444','#f472b6','#34d399','#fb923c'];
function R(n){return Math.round((n+Number.EPSILON)*100)/100;}
function fmtNum(n){return R(n).toLocaleString('es-ES',{minimumFractionDigits:2,maximumFractionDigits:2});}
function fmtInput(n){return R(n).toFixed(2).replace('.', ',');}
function fmtPct(n){return fmtInput(n)+'%';}
function fmt(n){return '$'+fmtNum(n);}
function parseNum(v){if(v===null||v===undefined||v==='')return 0;let s=String(v).trim();if(!s)return 0;s=s.replace(/\./g,'').replace(',', '.');let n=parseFloat(s);return Number.isFinite(n)?R(n):0;}
const COL_IDS = [{id:'producto',inp:true,type:'text'},{id:'cantidad',inp:true,type:'number'},{id:'precioBase',inp:true,type:'number'},{id:'tInt',inp:true,type:'number'},{id:'comision',inp:true,type:'number'},{id:'tMar',inp:true,type:'number'},{id:'seguro',calc:true},{id:'arancel',calc:true},{id:'tiempo',calc:true},{id:'operativos',calc:true},{id:'ventas',calc:true},{id:'subtotal',calc:true},{id:'ganancia',calc:true},{id:'subtotalGan',calc:true},{id:'invPrimaria',calc:true},{id:'invTotal',calc:true},{id:'retornoBruto',calc:true},{id:'gananciaBruta',calc:true}];
const SUM_COLS = ['invPrimaria','invTotal','retornoBruto','gananciaBruta'];
function getColNames(p){return ['PRODUCTO','CANTIDAD','PRECIO BASE','TRANSP. INTERNO','COMISIÓN','TRANSP. MARÍTIMO',`SEGURO DE ENVÍO ${fmtPct(p.seguro)}`,`ARANCEL ESTIMADO ${fmtPct(p.arancel)}`,'COSTO TIEMPO INVERSIÓN',`COSTOS OPERATIVOS ${fmtPct(p.operativos)}`,`COSTOS DE VENTAS ${fmtPct(p.ventas)}`,'SUBTOTAL POR UNIDAD',`% GANANCIA ${fmtPct(p.ganancia)}`,'SUBTOTAL + GANANCIA','INVERSIÓN PRIMARIA TOTAL','INVERSIÓN TOTAL','RETORNO BRUTO TOTAL','GANANCIA BRUTA TOTAL'];}
function mkRow(){return{producto:'',cantidad:'',precioBase:'',tInt:'',comision:'',tMar:'',img:null};}
function mkShipment(nm){let r=[mkRow()];return{name:nm,rows:r,_s:null,pcts:{operativos:7,costoTiempo:15,ventas:7,ganancia:20,seguro:5,arancel:40}};}
function renderTabs(){let c=document.getElementById('tabsContainer'),h='';shipments.forEach((s,i)=>{let cls=i===activeShipment?'tab-btn active':'tab-btn';let rm=shipments.length>1?`<button class="tab-remove" onclick="event.stopPropagation();rmShip(${i})"><i class="fas fa-times"></i></button>`:'';h+=`<button class="${cls}" onclick="switchTab(${i})">${s.name}${rm}</button>`;});h+=`<button class="btn btn-outline btn-sm" style="border-radius:8px 8px 0 0;margin-bottom:-1px" onclick="addShip()"><i class="fas fa-plus"></i> Nuevo envio</button>`;c.innerHTML=h;}
function renderTable(){let s=shipments[activeShipment];let names=getColNames(s.pcts);let hh='<tr><th class="th-img">IMG</th><th class="th-num">#</th>';COL_IDS.forEach(c=>{let thCls='';if(c.id==='subtotalGan') thCls=' class="col-subtotal-gan"';else if(c.id==='invPrimaria') thCls=' class="col-invPrimaria"';else if(c.id==='invTotal') thCls=' class="col-invTotal"';else if(c.id==='retornoBruto') thCls=' class="col-retornoBruto"';else if(c.id==='gananciaBruta') thCls=' class="col-gananciaBruta"';hh+=`<th${thCls}>${names[COL_IDS.indexOf(c)]}</th>`;});hh+='</tr>';document.getElementById('tableHead').innerHTML=hh;let bb='';s.rows.forEach((row,i)=>{bb+='<tr>';let imgH=row.img?`<img src="${row.img}" alt="">`:`<i class="fas fa-camera img-icon"></i>`;let rmH=row.img?`<button class="img-remove" onclick="event.stopPropagation();rmImg(${i})"><i class="fas fa-times"></i></button>`:'';bb+=`<td><div class="img-cell" onclick="trigImg(${i})">${imgH}${rmH}</div></td>`;bb+=`<td><span class="row-num">${i+1}</span></td>`;COL_IDS.forEach(col=>{let tdCls=col.id==='subtotalGan'?'col-subtotal-gan':'';if(col.id==='invPrimaria') tdCls='col-invPrimaria';if(col.id==='invTotal') tdCls='col-invTotal';if(col.id==='retornoBruto') tdCls='col-retornoBruto';if(col.id==='gananciaBruta') tdCls='col-gananciaBruta';if(col.calc){bb+=`<td class="${tdCls}"><span class="cell-calc${tdCls?(' '+tdCls):''}" id="c-${col.id}-${i}">-</span></td>`;}else{let val=row[col.id]||'';let cls=col.id==='producto'?' input-name':'';let ph=col.id==='producto'?'Producto...':'0';bb+=`<td class="${tdCls}"><input type="text" inputmode="decimal" class="cell-input${cls}" value="${val}" data-r="${i}" data-c="${col.id}" oninput="onInp(this)" placeholder="${ph}"></td>`;}});bb+='</tr>';});bb+='<tr class="row-total"><td></td><td></td>';COL_IDS.forEach(col=>{if(SUM_COLS.includes(col.id)){let tdClass='';if(col.id==='invPrimaria') tdClass='col-invPrimaria';else if(col.id==='invTotal') tdClass='col-invTotal';else if(col.id==='retornoBruto') tdClass='col-retornoBruto';else if(col.id==='gananciaBruta') tdClass='col-gananciaBruta';bb+=`<td class="${tdClass}"><span class="total-value${tdClass?(' '+tdClass):''}" id="t-${col.id}">$0.00</span></td>`;}else bb+='<td></td>';});bb+='<td></td></tr>';document.getElementById('tableBody').innerHTML=bb;}
function renderParts(){if(!Array.isArray(participants)||participants.length===0){participants=[{name:'Daniel',pct:100}];}let h='';participants.forEach((p,i)=>{let c=PCOL[i%PCOL.length];h+=`<tr><td><div class="part-color" style="background:${c}"></div></td><td><input class="part-name-input" value="${p.name}" onchange="participants[${i}].name=this.value;updPartChart()" placeholder="Nombre..."></td><td><div class="part-pct-wrap" style="justify-content:flex-end"><input type="text" inputmode="decimal" class="part-pct-input" value="${fmtInput(p.pct)}" onchange="onPctCh(${i},this.value)" oninput="onPctCh(${i},this.value)"><span class="part-pct-sym">%</span></div></td><td style="text-align:center">${participants.length>1?`<button class="btn-icon" style="width:22px;height:22px;font-size:8px" onclick="rmPart(${i})" title="Quitar"><i class="fas fa-times"></i></button>`:''}</td></tr>`;});document.getElementById('partBody').innerHTML=h;updPartChart();}
function syncPctInputs(){let p=shipments[activeShipment].pcts;document.getElementById('pctOperativos').value=fmtInput(p.operativos);document.getElementById('pctCostoTiempo').value=fmtInput(p.costoTiempo);document.getElementById('pctVentas').value=fmtInput(p.ventas);document.getElementById('pctGanancia').value=fmtInput(p.ganancia);document.getElementById('pctSeguro').value=fmtInput(p.seguro);document.getElementById('pctArancel').value=fmtInput(p.arancel);document.getElementById('pctPanelName').textContent=shipments[activeShipment].name;}
function renderAll(){renderTabs();syncPctInputs();renderTable();recalc();renderParts();}
function positionPanel(panelId, btnId){let panel=document.getElementById(panelId);let btn=document.getElementById(btnId);if(!panel||!btn)return;let rect=btn.getBoundingClientRect();let top=rect.bottom+8;let right=window.innerWidth-rect.right;if(top+350>window.innerHeight)top=rect.top-350;panel.style.top=top+'px';panel.style.right=right+'px';panel.style.left='auto';}
function togglePctPanel(){let panel=document.getElementById('pctPanel');if(panel.classList.contains('open')){panel.classList.remove('open');}else{document.getElementById('settingsMenu').classList.remove('open');positionPanel('pctPanel','pctBtn');panel.classList.add('open');}}
function toggleSettings(){let panel=document.getElementById('settingsMenu');if(panel.classList.contains('open')){panel.classList.remove('open');}else{document.getElementById('pctPanel').classList.remove('open');positionPanel('settingsMenu','settingsBtn');panel.classList.add('open');}}
function updPct(key,val){let v=parseNum(val);v=R(Math.max(0,Math.min(100,v)));shipments[activeShipment].pcts[key]=v;let map={operativos:'pctOperativos',costoTiempo:'pctCostoTiempo',ventas:'pctVentas',ganancia:'pctGanancia',seguro:'pctSeguro',arancel:'pctArancel'};let el=document.getElementById(map[key]);if(el)el.value=fmtInput(v);updateColNames();recalc();}
function updateColNames(){let names=getColNames(shipments[activeShipment].pcts);let ths=document.querySelectorAll('#tableHead th');names.forEach((nm,i)=>{if(ths[i+2])ths[i+2].textContent=nm;});}
document.addEventListener('click',e=>{let pp=document.getElementById('pctPanel');if(pp.classList.contains('open')&&!pp.contains(e.target)&&!e.target.closest('#pctBtn'))pp.classList.remove('open');let sm=document.getElementById('settingsMenu');if(sm.classList.contains('open')&&!sm.contains(e.target)&&!e.target.closest('#settingsBtn'))sm.classList.remove('open');});
window.addEventListener('scroll',()=>{let pp=document.getElementById('pctPanel');if(pp.classList.contains('open')) positionPanel('pctPanel','pctBtn');let sm=document.getElementById('settingsMenu');if(sm.classList.contains('open')) positionPanel('settingsMenu','settingsBtn');},{passive:true});
function recalc(){let s=shipments[activeShipment], p=s.pcts;let sums={};SUM_COLS.forEach(c=>{sums[c]=0;});let margins=[];s.rows.forEach((row,i)=>{let qty=R(parseNum(row.cantidad));let price=R(parseNum(row.precioBase));let tInt=R(parseNum(row.tInt));let comision=R(parseNum(row.comision));let tMar=R(parseNum(row.tMar));let seguro=R(price*(p.seguro/100));let arancel=R(price*(p.arancel/100));let tiempo=R(price*(p.costoTiempo/100)*5);let subtotal1=R(price+tInt+comision+tMar+seguro+arancel+tiempo);let operativos=R(subtotal1*(p.operativos/100));let ventas=R(subtotal1*(p.ventas/100));let subtotalUnidad=R(subtotal1+operativos+ventas);let gananciaUnidad=R(subtotalUnidad*(p.ganancia/100));let subtotalMasGan=R(subtotalUnidad+gananciaUnidad);let invPrimaria=R((price+tInt+comision+tMar+seguro)*qty);let invTotal=R(subtotalUnidad*qty);let retornoBruto=R(subtotalMasGan*qty);let gananciaBruta=R(retornoBruto-invPrimaria);row._invTotal=invTotal;row._retornoBruto=retornoBruto;row._gananciaBruta=gananciaBruta;sums.invPrimaria=R(sums.invPrimaria+invPrimaria);sums.invTotal=R(sums.invTotal+invTotal);sums.retornoBruto=R(sums.retornoBruto+retornoBruto);sums.gananciaBruta=R(sums.gananciaBruta+gananciaBruta);if(retornoBruto>0) margins.push(R(gananciaBruta/retornoBruto));setCV('seguro',i,seguro);setCV('arancel',i,arancel);setCV('tiempo',i,tiempo);setCV('operativos',i,operativos);setCV('ventas',i,ventas);setCV('subtotal',i,subtotalUnidad);setCV('ganancia',i,gananciaUnidad);setCV('subtotalGan',i,subtotalMasGan);setCV('invPrimaria',i,invPrimaria);setCV('invTotal',i,invTotal);setCV('retornoBruto',i,retornoBruto);setCV('gananciaBruta',i,gananciaBruta, gananciaBruta>=0);});s._s=sums;SUM_COLS.forEach(c=>{let el=document.getElementById('t-'+c);if(el)el.textContent=fmt(sums[c]);});updKPIs();}
function setCV(id,i,v,pos){let el=document.getElementById('c-'+id+'-'+i);if(!el)return;let extra='';if(id==='subtotalGan') extra=' col-subtotal-gan';if(id==='invPrimaria') extra+=' col-invPrimaria';if(id==='invTotal') extra+=' col-invTotal';if(id==='retornoBruto') extra+=' col-retornoBruto';if(id==='gananciaBruta') extra+=' col-gananciaBruta';if(v===0){el.textContent='-';el.className='cell-calc'+extra;}else{el.textContent=fmt(v);el.className='cell-calc has-val'+(pos===false?' negative':' positive')+extra;}}
function updKPIs(){let a={iP:0,iT:0,r:0,g:0},margins=[];shipments.forEach(s=>{if(!s._s)return;a.iP=R(a.iP+s._s.invPrimaria);a.iT=R(a.iT+s._s.invTotal);a.r=R(a.r+s._s.retornoBruto);a.g=R(a.g+s._s.gananciaBruta);s.rows.forEach(rw=>{if(rw._retornoBruto>0)margins.push(R(rw._gananciaBruta/rw._retornoBruto));});});document.getElementById('kpi-invP').textContent=fmt(a.iP);document.getElementById('kpi-invT').textContent=fmt(a.iT);document.getElementById('kpi-ret').textContent=fmt(a.r);document.getElementById('kpi-gan').textContent=fmt(a.g);let avg=margins.length>0?R((margins.reduce((a,b)=>a+b,0)/margins.length)*100):0;document.getElementById('kpi-mar').textContent=fmtPct(avg);}
function onInp(el){let r=parseInt(el.dataset.r),c=el.dataset.c;shipments[activeShipment].rows[r][c]=el.value;recalc();scheduleSave();}
document.addEventListener('DOMContentLoaded',()=>{document.getElementById('imgUploader').addEventListener('change',function(e){if(!e.target.files.length||imgTarget===null)return;let reader=new FileReader();reader.onload=function(ev){shipments[activeShipment].rows[imgTarget].img=ev.target.result;let cell=document.querySelector(`.img-cell[onclick*="trigImg(${imgTarget})"]`);if(cell)cell.innerHTML=`<img src="${ev.target.result}" alt=""><button class="img-remove" onclick="event.stopPropagation();rmImg(${imgTarget})"><i class="fas fa-times"></i></button>`;scheduleSave();};reader.readAsDataURL(e.target.files[0]);e.target.value='';imgTarget=null;});});
function trigImg(idx){imgTarget=idx;document.getElementById('imgUploader').click();}
function rmImg(i){shipments[activeShipment].rows[i].img=null;let cell=document.querySelector(`.img-cell[onclick*="trigImg(${i})"]`);if(cell)cell.innerHTML='<i class="fas fa-camera img-icon"></i>';scheduleSave();}
function addRow(){shipments[activeShipment].rows.push(mkRow());renderTable();recalc();scheduleSave();}
function removeLastRow(){let s=shipments[activeShipment];if(s.rows.length<=1)return;s.rows.pop();renderTable();recalc();scheduleSave();}
function addShip(){let n=shipments.length+1;shipments.push(mkShipment('Envio '+n));activeShipment=shipments.length-1;renderAll();showToast('Envio '+n+' creado');scheduleSave();}
function rmShip(i){if(shipments.length<=1)return;let nm=shipments[i].name;shipments.splice(i,1);if(activeShipment>=shipments.length)activeShipment=shipments.length-1;renderAll();showToast(nm+' eliminado');scheduleSave();}
function switchTab(i){activeShipment=i;renderAll();scheduleSave();}
function addParticipant(){if(participants.length>=8){showToast('Maximo 8 participantes');return;}let used=participants.reduce((a,p)=>a+p.pct,0);let np=R(Math.max(0,100-used));if(np<=0&&participants.length>0){participants[participants.length-1].pct=R(participants[participants.length-1].pct-10);np=10;}participants.push({name:'Participante '+(participants.length+1),pct:np});normPcts();renderParts();showToast('Participante agregado');scheduleSave();}
function rmPart(i){if(participants.length<=1)return;participants.splice(i,1);normPcts();renderParts();scheduleSave();}
function onPctCh(idx,val){let v=parseNum(val);v=R(Math.max(0,Math.min(100,v)));participants[idx].pct=v;normPcts();let inputs=document.querySelectorAll('.part-pct-input');participants.forEach((p,i)=>{if(inputs[i])inputs[i].value=fmtInput(p.pct);});updPartChart();scheduleSave();}
function normPcts(){let total=R(participants.reduce((a,p)=>a+p.pct,0));if(total<=100)return;let over=R(total-100),otherSum=R(participants.reduce((a,p)=>a+p.pct,0));if(otherSum<=0)return;participants.forEach(p=>{p.pct=R(Math.max(0,p.pct-R(p.pct/otherSum*over)));});let ft=R(participants.reduce((a,p)=>a+p.pct,0));if(ft!==100&&participants.length>0)participants[participants.length-1].pct=R(Math.max(0,participants[participants.length-1].pct+(100-ft)));}
function updPartChart(){if(!partChart)return;partChart.data.labels=participants.map(p=>p.name);partChart.data.datasets[0].data=participants.map(p=>p.pct);partChart.data.datasets[0].backgroundColor=participants.map((_,i)=>PCOL[i%PCOL.length]+'b3');partChart.data.datasets[0].borderColor=participants.map((_,i)=>PCOL[i%PCOL.length]);partChart.update('none');let bh='';participants.forEach((p,i)=>{bh+=`<div class="part-bar-segment" style="width:${p.pct}%;background:${PCOL[i%PCOL.length]}" title="${p.name}: ${fmtPct(p.pct)}"></div>`;});document.getElementById('partBars').innerHTML=bh;let lh='';participants.forEach((p,i)=>{lh+=`<span style="font-size:10px;color:var(--muted);display:flex;align-items:center;gap:4px"><span style="width:8px;height:8px;border-radius:50%;background:${PCOL[i%PCOL.length]};display:inline-block;flex-shrink:0"></span>${p.name} ${fmtPct(p.pct)}</span>`;});document.getElementById('partLegend').innerHTML=lh;}
function initPartChart(){let canvas=document.getElementById('partChart');if(!canvas||!canvas.getContext)return;let ctx=canvas.getContext('2d');try{partChart=new Chart(ctx,{type:'doughnut',data:{labels:['Daniel'],datasets:[{data:[100],backgroundColor:['rgba(0,214,143,.65)'],borderColor:['rgba(0,214,143,1)'],borderWidth:2,hoverOffset:6}]},options:{responsive:true,maintainAspectRatio:false,cutout:'62%',animation:{duration:250},plugins:{legend:{display:false},tooltip:{backgroundColor:'#1a2540',borderColor:'#1e2d4a',borderWidth:1,titleColor:'#e8ecf4',bodyColor:'#6b7a94',padding:8,cornerRadius:8,callbacks:{label:c=>c.label+': '+fmtPct(c.parsed)}}}}});}catch(e){console.warn('Unable to initialize participation chart',e);partChart=null;}}
function changeColor(v,val){document.documentElement.style.setProperty(v,val);scheduleSave();}
function resetColors(){let d={'--accent':'#00d68f','--bg':'#0a0f1a','--card':'#151d2e','--fg':'#e8ecf4','--card2':'#1a2540','--muted':'#6b7a94'};Object.entries(d).forEach(([k,v])=>document.documentElement.style.setProperty(k,v));document.querySelectorAll('#settingsMenu input[type="color"]').forEach((p,i)=>{let k=Object.keys(d)[i];if(k)p.value=d[k];});currentFontSize=100;applyFontSize();showToast('Configuración restaurada');}
let currentFontSize=100;function increaseTextSize(){if(currentFontSize>=150)return;currentFontSize+=10;applyFontSize();}function decreaseTextSize(){if(currentFontSize<=80)return;currentFontSize-=10;applyFontSize();}function initializeBaseSizes(){let allElements=document.querySelectorAll('*');allElements.forEach(el=>{if(!el.dataset.baseFontSize){let computed=window.getComputedStyle(el);let fontSize=parseFloat(computed.fontSize);if(fontSize>0){el.dataset.baseFontSize=fontSize;}}});}function applyFontSize(){initializeBaseSizes();let scale=currentFontSize/100;let allElements=document.querySelectorAll('*');allElements.forEach(el=>{let base=parseFloat(el.dataset.baseFontSize||0);if(base>0){el.style.fontSize=(base*scale)+'px';}});document.getElementById('fontSizeDisplay').textContent=currentFontSize+'%';scheduleSave();}
function showToast(msg){let t=document.getElementById('toast');document.getElementById('toastMsg').textContent=msg;t.classList.add('show');clearTimeout(t._tm);t._tm=setTimeout(()=>t.classList.remove('show'),2000);}function saveState(){try{const state={shipments:shipments,participants:participants,activeShipment:activeShipment,currentFontSize:currentFontSize};const vars=['--accent','--bg','--card','--fg','--card2','--muted'];state.css={};vars.forEach(k=>state.css[k]=getComputedStyle(document.documentElement).getPropertyValue(k).trim()||null);localStorage.setItem('proyecto_state_v1',JSON.stringify(state));}catch(e){console.warn('saveState error',e);}}function loadState(){return new Promise(res=>{try{const raw=localStorage.getItem('proyecto_state_v1');if(!raw){res();return;}const state=JSON.parse(raw);if(state.shipments)shipments=state.shipments;if(state.participants)participants=state.participants;if(typeof state.activeShipment==='number')activeShipment=state.activeShipment;if(typeof state.currentFontSize==='number')currentFontSize=state.currentFontSize;if(state.css){Object.entries(state.css).forEach(([k,v])=>{if(v)document.documentElement.style.setProperty(k,v);});}}catch(e){console.warn('loadState error',e);}finally{res();}});}let _saveTimer=null;function scheduleSave(delay=800){if(_saveTimer)clearTimeout(_saveTimer);_saveTimer=setTimeout(()=>{_saveTimer=null;saveState();},delay);}async function initApp(){await loadState();initializeBaseSizes();applyFontSize();initPartChart();renderAll();if(!document.getElementById('partBody')?.children.length){renderParts();}}if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',()=>{initApp();});}else{initApp();}
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return Response(HTML_PAGE, mimetype="text/html; charset=utf-8")


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
