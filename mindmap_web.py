#!/usr/bin/env python3
"""Generate an interactive mind map as a self-contained HTML file.

Usage:
    python3 mindmap_web.py "Topic Name"
    python3 mindmap_web.py "Topic Name" --json-input /tmp/mindmap.json
    python3 mindmap_web.py "Topic Name" -o custom-name.html
"""

import argparse
import json
import os
import sys
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "mindmaps"


def call_claude(prompt, max_tokens=1500):
    try:
        import anthropic
    except ImportError:
        return None
    client = anthropic.Anthropic()
    resp = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    text = resp.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(text)


def generate_map(topic):
    prompt = f"""Create a mind map structure for: "{topic}"

Return JSON:
{{
    "center": "{topic}",
    "subtitle": "One-line description (under 8 words)",
    "branches": [
        {{"label": "Branch (2-4 words)", "children": ["Child 1 (3-6 words)", "Child 2", "Child 3"]}}
    ]
}}

Rules: exactly 6 branches, each with exactly 3 children. Be specific and insightful.
Return ONLY valid JSON."""

    result = call_claude(prompt)
    if result:
        return result

    return {
        "center": topic,
        "subtitle": "Explore by clicking nodes",
        "branches": [
            {"label": "Core Concepts", "children": ["Fundamental principles", "Key terminology", "Historical context"]},
            {"label": "How It Works", "children": ["Main mechanism", "Step-by-step process", "Internal components"]},
            {"label": "Applications", "children": ["Industry use cases", "Real-world examples", "Emerging trends"]},
            {"label": "Challenges", "children": ["Common problems", "Known limitations", "Open questions"]},
            {"label": "Best Practices", "children": ["Expert recommendations", "Proven strategies", "Tools and resources"]},
            {"label": "Advanced Topics", "children": ["Cutting-edge research", "Future directions", "Related fields"]},
        ]
    }


def build_html(data, api_key=None):
    data_json = json.dumps(data)
    api_key_js = json.dumps(api_key) if api_key else "null"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Mind Map: {data.get("center", "")}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
    background: #FCF9F1;
    font-family: 'Chalkboard SE', 'Comic Sans MS', 'Marker Felt', cursive;
    overflow: hidden; height: 100vh; width: 100vw;
}}
#controls {{
    position: fixed; top: 0; left: 0; right: 0; z-index: 10;
    background: rgba(252,249,241,0.92); backdrop-filter: blur(8px);
    padding: 10px 24px; display: flex; align-items: center; gap: 12px;
    border-bottom: 2px solid #C6C0B6;
}}
#controls h1 {{
    font-family: 'Marker Felt', 'Comic Sans MS', cursive;
    font-size: 20px; color: #26282E;
}}
#api-key-input {{
    padding: 6px 12px; font-size: 13px; border: 2px solid #C6C0B6;
    border-radius: 8px; background: #fff; font-family: monospace;
    outline: none; width: 320px;
}}
#api-key-input:focus {{ border-color: #3A6F68; }}
.status {{ font-size: 12px; color: #76706A; }}
.status.ok {{ color: #3A6F68; }}
#loading {{
    display: none; position: fixed; top: 50%; left: 50%;
    transform: translate(-50%, -50%); z-index: 20;
    background: rgba(0,0,0,0.75); color: #fff; padding: 16px 32px;
    border-radius: 12px; font-size: 18px;
}}
#hint {{
    position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
    color: #76706A; font-size: 13px; z-index: 10;
    background: rgba(252,249,241,0.8); padding: 6px 16px; border-radius: 8px;
}}
svg {{ display: block; }}
.node-group {{ cursor: pointer; }}
.node-group:hover .node-circle {{ filter: brightness(1.12); }}
.node-group:hover .node-rect {{ filter: brightness(1.08); }}
.link {{ fill: none; stroke-linecap: round; }}
.node-label {{ pointer-events: none; }}
</style>
</head>
<body>
<div id="controls">
    <h1>Mind Map Explorer</h1>
    <span style="color:#C6C0B6">|</span>
    <input id="api-key-input" type="password" placeholder="Paste ANTHROPIC_API_KEY to enable click-to-expand..." />
    <span id="api-status" class="status">Expand disabled</span>
</div>
<div id="loading">Expanding...</div>
<div id="hint">Click any node to expand it (requires API key above) &middot; Scroll to zoom &middot; Drag to pan</div>
<svg id="canvas"></svg>

<script>
const INITIAL_DATA = {data_json};
let ANTHROPIC_KEY = {api_key_js};

const COLORS = [
    {{fg:'#B0675F', bg:'#F9EEEC'}},
    {{fg:'#3A6F68', bg:'#EDF6F4'}},
    {{fg:'#6C8C64', bg:'#F0F7EE'}},
    {{fg:'#7A5880', bg:'#F3EDF6'}},
    {{fg:'#526E94', bg:'#EDF2FA'}},
    {{fg:'#A6823A', bg:'#FAF6EA'}},
    {{fg:'#946E52', bg:'#FAF0E8'}},
    {{fg:'#5A8070', bg:'#ECF6F0'}},
];

let nodes = [], links = [], nodeId = 0;
let svg, gLinks, gNodes;
let width, height;
let tf = {{ x: 0, y: 0, k: 1 }};
let dragging = false, ds = {{x:0,y:0}}, ts = {{x:0,y:0}};

function init() {{
    svg = document.getElementById('canvas');
    resize();
    window.addEventListener('resize', resize);

    const keyInput = document.getElementById('api-key-input');
    if (ANTHROPIC_KEY) {{
        keyInput.value = '••••••••' + ANTHROPIC_KEY.slice(-8);
        document.getElementById('api-status').textContent = 'Expand enabled';
        document.getElementById('api-status').className = 'status ok';
    }}
    keyInput.addEventListener('change', () => {{
        const v = keyInput.value.trim();
        if (v && v.startsWith('sk-')) {{
            ANTHROPIC_KEY = v;
            document.getElementById('api-status').textContent = 'Expand enabled';
            document.getElementById('api-status').className = 'status ok';
        }}
    }});

    svg.addEventListener('mousedown', e => {{
        if (!e.target.closest('.node-group')) {{
            dragging = true; ds = {{x:e.clientX, y:e.clientY}}; ts = {{x:tf.x, y:tf.y}};
        }}
    }});
    svg.addEventListener('mousemove', e => {{
        if (!dragging) return;
        tf.x = ts.x + (e.clientX - ds.x);
        tf.y = ts.y + (e.clientY - ds.y);
        applyTf();
    }});
    svg.addEventListener('mouseup', () => dragging = false);
    svg.addEventListener('mouseleave', () => dragging = false);
    svg.addEventListener('wheel', e => {{
        e.preventDefault();
        const s = e.deltaY > 0 ? 0.92 : 1.08;
        const r = svg.getBoundingClientRect();
        const mx = e.clientX - r.left, my = e.clientY - r.top;
        tf.x = mx - (mx - tf.x) * s;
        tf.y = my - (my - tf.y) * s;
        tf.k = Math.max(0.15, Math.min(4, tf.k * s));
        applyTf();
    }}, {{ passive: false }});

    const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    g.id = 'world'; svg.appendChild(g);
    gLinks = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    gNodes = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    g.appendChild(gLinks); g.appendChild(gNodes);

    buildMap(INITIAL_DATA);
}}

function resize() {{
    width = window.innerWidth; height = window.innerHeight;
    svg.setAttribute('width', width); svg.setAttribute('height', height);
}}
function applyTf() {{
    document.getElementById('world').setAttribute('transform',
        `translate(${{tf.x}},${{tf.y}}) scale(${{tf.k}})`);
}}

function buildMap(data) {{
    nodes = []; links = []; nodeId = 0;
    gLinks.innerHTML = ''; gNodes.innerHTML = '';
    const cx = width/2, cy = height/2;
    const center = addNode(data.center, data.subtitle||'', cx, cy, 'center', null, -1);
    const branches = data.branches || [];
    const n = branches.length, radius = 260;
    branches.forEach((b, i) => {{
        const a = (2*Math.PI*i/n) - Math.PI/2;
        const bx = cx + radius*Math.cos(a), by = cy + radius*Math.sin(a);
        const bn = addNode(b.label, '', bx, by, 'branch', center, i);
        addLink(center, bn, i);
        (b.children||[]).forEach((c, j) => {{
            const sp = Math.PI*0.5, nc = b.children.length;
            let ca = a;
            if (nc > 1) ca = a - sp/2 + sp*j/(nc-1);
            const childR = 160;
            const ccx = bx + childR*Math.cos(ca), ccy = by + childR*Math.sin(ca);
            const cn = addNode(c, '', ccx, ccy, 'leaf', bn, i);
            addLink(bn, cn, i);
        }});
    }});
    tf = {{x:0,y:0,k:1}}; applyTf();
    render();
}}

function addNode(label, subtitle, x, y, type, parent, ci) {{
    const n = {{id:nodeId++, label, subtitle, x, y, type, parent, colorIdx:ci, expanded: type==='center'}};
    nodes.push(n); return n;
}}
function addLink(s, t, ci) {{ links.push({{source:s, target:t, colorIdx:ci}}); }}

function render() {{
    gLinks.innerHTML = ''; gNodes.innerHTML = '';
    links.forEach(l => {{
        const c = COLORS[Math.abs(l.colorIdx) % COLORS.length];
        const p = document.createElementNS('http://www.w3.org/2000/svg','path');
        const sx=l.source.x, sy=l.source.y, tx=l.target.x, ty=l.target.y;
        const mx=(sx+tx)/2+(ty-sy)*0.12, my=(sy+ty)/2-(tx-sx)*0.12;
        p.setAttribute('d',`M${{sx}},${{sy}} Q${{mx}},${{my}} ${{tx}},${{ty}}`);
        p.setAttribute('class','link');
        p.setAttribute('stroke', c.fg);
        p.setAttribute('stroke-width', l.target.type==='leaf'?2:3);
        p.setAttribute('opacity','0.45');
        gLinks.appendChild(p);
    }});
    nodes.forEach(node => {{
        const g = document.createElementNS('http://www.w3.org/2000/svg','g');
        g.setAttribute('class','node-group');
        g.setAttribute('transform',`translate(${{node.x}},${{node.y}})`);
        if (node.type==='center') {{
            const sh = mkCircle(3,3,84,'#305A56'); g.appendChild(sh);
            const ci = mkCircle(0,0,82,'#3A6F68'); ci.classList.add('node-circle'); g.appendChild(ci);
            g.appendChild(svgText(node.label,140,'#fff',24,true));
            if (node.subtitle) {{
                const sub = svgText(node.subtitle,140,'rgba(220,230,225,0.8)',14,false);
                sub.setAttribute('transform','translate(0,28)');
                g.appendChild(sub);
            }}
        }} else if (node.type==='branch') {{
            const c = COLORS[Math.abs(node.colorIdx) % COLORS.length];
            const w=160, h=60;
            g.appendChild(mkRect(-w/2+2,-h/2+2,w,h,12,'rgba(0,0,0,0.08)'));
            const r = mkRect(-w/2,-h/2,w,h,12,c.fg);
            r.classList.add('node-rect'); g.appendChild(r);
            g.appendChild(svgText(node.label,w-18,'#fff',18,true));
            if (!node.expanded) {{
                const plus = mkSvgEl('text'); plus.setAttribute('x',w/2-18); plus.setAttribute('y',h/2-10);
                plus.textContent='+'; plus.setAttribute('font-size','16');
                plus.setAttribute('fill','rgba(255,255,255,0.5)');
                plus.style.pointerEvents='none'; g.appendChild(plus);
            }}
            g.addEventListener('click', e => {{ e.stopPropagation(); expandNode(node); }});
        }} else {{
            const c = COLORS[Math.abs(node.colorIdx) % COLORS.length];
            const w=170, h=48;
            const r = mkRect(-w/2,-h/2,w,h,10,c.bg,c.fg,1.5);
            r.classList.add('node-rect'); g.appendChild(r);
            g.appendChild(svgText(node.label,w-16,'#38362E',15,false));
            if (!node.expanded) {{
                g.addEventListener('click', e => {{ e.stopPropagation(); expandNode(node); }});
            }}
        }}
        gNodes.appendChild(g);
    }});
}}

function mkSvgEl(tag) {{ return document.createElementNS('http://www.w3.org/2000/svg',tag); }}
function mkCircle(cx,cy,r,fill) {{
    const c=mkSvgEl('circle'); c.setAttribute('cx',cx); c.setAttribute('cy',cy);
    c.setAttribute('r',r); c.setAttribute('fill',fill); return c;
}}
function mkRect(x,y,w,h,rx,fill,stroke,sw) {{
    const r=mkSvgEl('rect'); r.setAttribute('x',x); r.setAttribute('y',y);
    r.setAttribute('width',w); r.setAttribute('height',h); r.setAttribute('rx',rx);
    r.setAttribute('fill',fill);
    if(stroke) {{ r.setAttribute('stroke',stroke); r.setAttribute('stroke-width',sw); }}
    return r;
}}

function svgText(str, maxW, fill, fs, bold) {{
    const g = mkSvgEl('g'); g.setAttribute('class','node-label');
    const cw = fs*0.55, mc = Math.floor(maxW/cw);
    const words = str.split(' ');
    const lines = []; let cur = '';
    words.forEach(w => {{
        const t = cur ? cur+' '+w : w;
        if (t.length > mc && cur) {{ lines.push(cur); cur=w; }} else cur=t;
    }});
    if (cur) lines.push(cur);
    const lh = fs*1.3, th = lines.length*lh, sy = -th/2+fs*0.35;
    lines.forEach((line,i) => {{
        const t = mkSvgEl('text'); t.setAttribute('x',0); t.setAttribute('y',sy+i*lh);
        t.setAttribute('text-anchor','middle'); t.setAttribute('fill',fill);
        t.setAttribute('font-size',fs);
        t.setAttribute('font-family',"'Chalkboard SE','Comic Sans MS',cursive");
        if(bold) t.setAttribute('font-weight','bold');
        t.textContent=line; g.appendChild(t);
    }});
    return g;
}}

async function expandNode(node) {{
    if (node.expanded) return;
    if (!ANTHROPIC_KEY) {{
        alert('Paste your ANTHROPIC_API_KEY in the top bar to enable node expansion.');
        return;
    }}
    node.expanded = true;
    showLoading('Expanding "'+node.label+'"...');
    try {{
        const rootLabel = (nodes.find(n=>n.type==='center')||{{}}).label||'';
        const prompt = `In the context of "${{rootLabel}}", expand "${{node.label}}" into sub-topics.\\nReturn JSON: {{"children":["Sub-topic 1 (3-6 words)","Sub-topic 2","Sub-topic 3","Sub-topic 4"]}}\\nRules: exactly 4 children, 3-6 words each, specific. Return ONLY valid JSON.`;
        const resp = await fetch('https://api.anthropic.com/v1/messages', {{
            method: 'POST',
            headers: {{
                'Content-Type': 'application/json',
                'x-api-key': ANTHROPIC_KEY,
                'anthropic-version': '2023-06-01',
                'anthropic-dangerous-direct-browser-access': 'true'
            }},
            body: JSON.stringify({{
                model: 'claude-sonnet-4-6',
                max_tokens: 500,
                messages: [{{role:'user', content:prompt}}]
            }})
        }});
        const result = await resp.json();
        if (result.error) {{ alert(result.error.message); node.expanded=false; return; }}
        let text = result.content[0].text.trim();
        if (text.startsWith('```')) text = text.split('\\n',1)[1].split('```')[0].trim();
        const data = JSON.parse(text);
        const children = data.children || [];
        if (!children.length) {{ node.expanded=false; return; }}

        let baseAngle = 0;
        if (node.parent) baseAngle = Math.atan2(node.y-node.parent.y, node.x-node.parent.x);
        const cr = 150, spread = Math.PI*0.6, n = children.length;
        children.forEach((child, i) => {{
            let a = baseAngle;
            if (n>1) a = baseAngle - spread/2 + spread*i/(n-1);
            const cx = node.x+cr*Math.cos(a), cy = node.y+cr*Math.sin(a);
            const cn = addNode(child,'',cx,cy,'leaf',node,node.colorIdx);
            addLink(node,cn,node.colorIdx);
        }});
        render();
    }} catch(err) {{
        alert('Error: '+err.message);
        node.expanded=false;
    }} finally {{ hideLoading(); }}
}}

function showLoading(m) {{
    const el=document.getElementById('loading'); el.textContent=m; el.style.display='block';
}}
function hideLoading() {{ document.getElementById('loading').style.display='none'; }}

init();
</script>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="Generate an interactive mind map HTML file")
    parser.add_argument("topic", help="Topic for the mind map")
    parser.add_argument("--json-input", help="Use pre-generated JSON instead of calling Claude API")
    parser.add_argument("-o", "--output", help="Output filename (default: topic-slug-mindmap.html)")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(exist_ok=True)

    if args.json_input:
        with open(args.json_input) as f:
            data = json.load(f)
        print(f"Loaded content from {args.json_input}")
    else:
        print(f"Generating mind map content for: {args.topic}")
        data = generate_map(args.topic)

    api_key = os.environ.get("ANTHROPIC_API_KEY")

    slug = args.topic.lower().replace(" ", "-").replace(":", "").replace("/", "-")[:50]
    outname = args.output or f"{slug}-mindmap.html"
    outpath = OUTPUT_DIR / outname

    print("Building interactive HTML...")
    html = build_html(data, api_key)
    outpath.write_text(html, encoding="utf-8")
    print(f"Saved to: {outpath}")


if __name__ == "__main__":
    main()
