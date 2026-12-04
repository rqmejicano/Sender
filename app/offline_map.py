import json


def build_offline_html(title: str, geojson: dict, elevation: list) -> str:
    geo_json = json.dumps(geojson)
    elev_json = json.dumps(elevation)
    safe_title = title.replace("<", "&lt;").replace(">", "&gt;")

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>{safe_title} · Mapa offline</title>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
  body {{ margin: 0; font-family: system-ui, sans-serif; background: #f5f5f4; }}
  header {{ padding: 16px 20px; background: #065f46; color: white; }}
  header h1 {{ margin: 0; font-size: 1.1rem; }}
  header p  {{ margin: 4px 0 0; font-size: .8rem; opacity: .85; }}
  #map {{ height: 70vh; }}
  #elev {{ padding: 20px; background: white; }}
  .note {{ padding: 12px 20px; font-size: .8rem; color: #57534e; background: #fffbeb; border-top: 1px solid #fde68a; }}
</style>
</head>
<body>
<header>
  <h1>🥾 {safe_title}</h1>
  <p>Mapa y perfil de elevación — guarda este archivo en tu móvil</p>
</header>
<div id="map"></div>
<div id="elev"><canvas id="chart" height="90"></canvas></div>
<p class="note">⚠️ Guarda este archivo en tu teléfono.</p>
<script>
  const geo  = {geo_json};
  const elev = {elev_json};
  const map  = L.map('map');
  L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
    attribution: '&copy; OpenStreetMap'
  }}).addTo(map);
  const layer = L.geoJSON(geo, {{ style: {{ color: '#059669', weight: 4 }} }}).addTo(map);
  map.fitBounds(layer.getBounds());
  if (elev.length) {{
    new Chart(document.getElementById('chart'), {{
      type: 'line',
      data: {{
        labels: elev.map(p => p.dist),
        datasets: [{{
          label: 'Altitud (m)',
          data: elev.map(p => p.elev),
          borderColor: '#059669',
          backgroundColor: 'rgba(5,150,105,.15)',
          fill: true, tension: .3
        }}]
      }},
      options: {{
        plugins: {{ legend: {{ display: false }} }},
        scales: {{
          x: {{ title: {{ display: true, text: 'Distancia (km)' }} }},
          y: {{ title: {{ display: true, text: 'Altitud (m)' }} }}
        }}
      }}
    }});
  }}
</script>
</body>
</html>"""