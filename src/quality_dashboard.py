"""
Dashboard de visualização de Data Quality
Gera dashboard HTML interativo com métricas históricas
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict
import base64


class QualityDashboard:
    """Dashboard interativo de Data Quality"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.quality_dir = self.project_root / "data" / "quality"
        self.history_dir = self.quality_dir / "history"
        self.alerts_dir = self.quality_dir / "alerts"
        self.dashboard_dir = self.quality_dir / "dashboards"
        self.dashboard_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_dashboard(self, days: int = 7) -> Path:
        """
        Gera dashboard HTML completo com histórico
        
        Args:
            days: Número de dias de histórico para mostrar
        
        Returns:
            Path do dashboard HTML gerado
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        dashboard_file = self.dashboard_dir / f"quality_dashboard_{timestamp}.html"
        
        # Coleta dados
        history_data = self._load_history(days)
        alert_data = self._load_alerts(days)
        
        # CSS e JavaScript
        css = """
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 20px;
            }
            .container { 
                max-width: 1400px; 
                margin: 0 auto; 
                background: white; 
                border-radius: 15px; 
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                overflow: hidden;
            }
            .header { 
                background: linear-gradient(135deg, #ec0000 0%, #a30000 100%);
                color: white; 
                padding: 40px; 
                text-align: center;
            }
            .header h1 { font-size: 36px; margin-bottom: 10px; }
            .header p { font-size: 18px; opacity: 0.9; }
            
            .stats-grid { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); 
                gap: 20px; 
                padding: 30px;
            }
            .stat-card { 
                background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                padding: 25px; 
                border-radius: 10px; 
                text-align: center;
                transition: transform 0.3s ease;
            }
            .stat-card:hover { transform: translateY(-5px); box-shadow: 0 5px 20px rgba(0,0,0,0.1); }
            .stat-card .value { font-size: 42px; font-weight: bold; margin: 15px 0; }
            .stat-card .label { font-size: 14px; color: #666; text-transform: uppercase; letter-spacing: 1px; }
            .stat-card.success .value { color: #28a745; }
            .stat-card.danger .value { color: #dc3545; }
            .stat-card.warning .value { color: #ffc107; }
            
            .section { padding: 30px; border-top: 1px solid #e0e0e0; }
            .section h2 { 
                font-size: 24px; 
                margin-bottom: 20px; 
                color: #333;
                border-left: 4px solid #ec0000;
                padding-left: 15px;
            }
            
            .chart-container { 
                background: #f8f9fa; 
                padding: 25px; 
                border-radius: 10px; 
                margin: 20px 0;
            }
            
            table { width: 100%; border-collapse: collapse; margin: 20px 0; }
            thead { background: #ec0000; color: white; }
            th { padding: 15px; text-align: left; font-weight: 600; }
            td { padding: 12px 15px; border-bottom: 1px solid #e0e0e0; }
            tbody tr:hover { background: #f8f9fa; }
            
            .badge { 
                display: inline-block; 
                padding: 5px 12px; 
                border-radius: 20px; 
                font-size: 12px; 
                font-weight: bold;
            }
            .badge.success { background: #d4edda; color: #155724; }
            .badge.danger { background: #f8d7da; color: #721c24; }
            .badge.warning { background: #fff3cd; color: #856404; }
            
            .alert-box { 
                background: #fff3cd; 
                border-left: 4px solid #ffc107; 
                padding: 15px; 
                margin: 15px 0; 
                border-radius: 5px;
            }
            .alert-box.danger { background: #f8d7da; border-left-color: #dc3545; }
            
            .timestamp { color: #666; font-size: 14px; margin-top: 30px; text-align: center; padding: 20px; }
            
            /* ASCII Chart Styling */
            .ascii-chart { 
                font-family: 'Courier New', monospace; 
                font-size: 12px; 
                line-height: 1.4;
                background: #2d2d2d;
                color: #00ff00;
                padding: 20px;
                border-radius: 8px;
                overflow-x: auto;
                white-space: pre;
            }
        </style>
        """
        
        js = """
        <script>
            function updateTime() {
                const now = new Date();
                document.getElementById('current-time').textContent = now.toLocaleString('pt-BR');
            }
            setInterval(updateTime, 1000);
            window.onload = updateTime;
        </script>
        """
        
        # HTML Structure
        html_parts = [
            "<!DOCTYPE html><html lang='pt-BR'><head>",
            "<meta charset='utf-8'>",
            "<meta name='viewport' content='width=device-width, initial-scale=1.0'>",
            "<title>Data Quality Dashboard - Santander DM</title>",
            css, js,
            "</head><body>",
            "<div class='container'>",
            
            # Header
            "<div class='header'>",
            "<h1>📊 Data Quality Dashboard</h1>",
            "<p>Projeto Santander Data Management</p>",
            "<p style='font-size: 14px; opacity: 0.8; margin-top: 10px;'>",
            f"Histórico dos últimos {days} dias</p>",
            "</div>",
            
            # Stats Grid
            "<div class='stats-grid'>"
        ]
        
        # Calculate stats
        stats = self._calculate_stats(history_data, alert_data)
        
        # Stat Cards
        stat_cards = [
            ('success', '✅', 'Qualidade Média', f"{stats['avg_score']:.1f}%"),
            ('warning', '⚠️', 'Checks Realizados', f"{stats['total_checks']:,}"),
            ('danger' if stats['failed_checks'] > 0 else 'success', '🎯', 
             'Checks com Falha', str(stats['failed_checks'])),
            ('warning' if stats['active_alerts'] > 0 else 'success', '🚨', 
             'Alertas Ativos', str(stats['active_alerts']))
        ]
        
        for card_type, icon, label, value in stat_cards:
            html_parts.extend([
                f"<div class='stat-card {card_type}'>",
                f"<div style='font-size: 32px;'>{icon}</div>",
                f"<div class='value'>{value}</div>",
                f"<div class='label'>{label}</div>",
                "</div>"
            ])
        
        html_parts.append("</div>")
        
        # Quality Trend Section
        html_parts.extend([
            "<div class='section'>",
            "<h2>📈 Tendência de Qualidade</h2>",
            "<div class='chart-container'>"
        ])
        
        # ASCII Chart
        if len(history_data) > 0:
            ascii_chart = self._generate_ascii_chart(history_data)
            html_parts.extend([
                "<div class='ascii-chart'>",
                ascii_chart,
                "</div>"
            ])
        else:
            html_parts.append("<p>Sem dados históricos disponíveis</p>")
        
        html_parts.append("</div></div>")
        
        # Layer Summary Section
        html_parts.extend([
            "<div class='section'>",
            "<h2>🎯 Resumo por Layer</h2>",
            "<table><thead><tr>",
            "<th>Layer</th><th>Último Check</th><th>Score</th><th>Status</th><th>Registros</th>",
            "</tr></thead><tbody>"
        ])
        
        layer_summary = self._get_layer_summary(history_data)
        for layer, data in layer_summary.items():
            status_badge = "success" if data['score'] >= 95 else ("warning" if data['score'] >= 80 else "danger")
            status_text = "✅ PASS" if data['score'] >= 95 else ("⚠️ WARNING" if data['score'] >= 80 else "❌ FAIL")
            
            html_parts.extend([
                f"<tr><td><b>{layer.upper()}</b></td>",
                f"<td>{data['timestamp']}</td>",
                f"<td><b>{data['score']:.1f}%</b></td>",
                f"<td><span class='badge {status_badge}'>{status_text}</span></td>",
                f"<td>{data['rows']:,}</td></tr>"
            ])
        
        html_parts.append("</tbody></table></div>")
        
        # Recent Alerts Section
        if len(alert_data) > 0:
            html_parts.extend([
                "<div class='section'>",
                "<h2>🚨 Alertas Recentes</h2>"
            ])
            
            for alert in alert_data[:5]:  # Top 5 alerts
                severity_class = "danger" if alert['severity'] == 'HIGH' else "warning"
                html_parts.extend([
                    f"<div class='alert-box {severity_class}'>",
                    f"<p><b>{alert['layer'].upper()}</b> - {alert['timestamp']}</p>",
                    f"<p>{alert['message']}</p>",
                    f"<p><small>Score: {alert['score']*100:.1f}% | ",
                    f"Falhas: {', '.join(alert['failed_validations'])}</small></p>",
                    "</div>"
                ])
            
            html_parts.append("</div>")
        
        # Footer
        html_parts.extend([
            "<div class='timestamp'>",
            f"<p>🕐 Gerado em: <span id='current-time'></span></p>",
            f"<p style='margin-top: 10px; font-size: 12px; opacity: 0.7;'>",
            f"Santander Academia - Data Expert Challenge 2026</p>",
            "</div>",
            "</div></body></html>"
        ])
        
        # Write file
        dashboard_file.write_text('\n'.join(html_parts), encoding='utf-8')
        
        print(f"✅ Dashboard gerado: {dashboard_file}")
        return dashboard_file
    
    def _load_history(self, days: int) -> List[Dict]:
        """Carrega histórico de qualidade"""
        history = []
        cutoff = datetime.now() - timedelta(days=days)
        
        for history_file in self.history_dir.glob("quality_history_*.jsonl"):
            with open(history_file, 'r', encoding='utf-8') as f:
                for line in f:
                    entry = json.loads(line)
                    entry_time = datetime.fromisoformat(entry['timestamp'])
                    if entry_time >= cutoff:
                        history.append(entry)
        
        return sorted(history, key=lambda x: x['timestamp'])
    
    def _load_alerts(self, days: int) -> List[Dict]:
        """Carrega alertas recentes"""
        alerts = []
        cutoff = datetime.now() - timedelta(days=days)
        
        for alert_file in self.alerts_dir.glob("alert_*.json"):
            # Parse timestamp from filename
            try:
                parts = alert_file.stem.split('_')
                file_date = datetime.strptime(f"{parts[-2]}_{parts[-1]}", "%Y%m%d_%H%M%S")
                if file_date >= cutoff:
                    alert_data = json.loads(alert_file.read_text(encoding='utf-8'))
                    alerts.append(alert_data)
            except:
                continue
        
        return sorted(alerts, key=lambda x: x['timestamp'], reverse=True)
    
    def _calculate_stats(self, history: List[Dict], alerts: List[Dict]) -> Dict:
        """Calcula estatísticas agregadas"""
        if len(history) == 0:
            return {
                'avg_score': 0.0,
                'total_checks': 0,
                'failed_checks': 0,
                'active_alerts': len(alerts)
            }
        
        scores = [h['overall_score'] * 100 for h in history]
        failed = sum(1 for h in history if not h['passed'])
        
        return {
            'avg_score': sum(scores) / len(scores),
            'total_checks': len(history),
            'failed_checks': failed,
            'active_alerts': len(alerts)
        }
    
    def _get_layer_summary(self, history: List[Dict]) -> Dict:
        """Resume último status de cada layer"""
        summary = {}
        
        for layer in ['bronze', 'silver', 'gold']:
            layer_history = [h for h in history if h['layer'] == layer]
            if len(layer_history) > 0:
                latest = layer_history[-1]
                summary[layer] = {
                    'timestamp': datetime.fromisoformat(latest['timestamp']).strftime('%Y-%m-%d %H:%M'),
                    'score': latest['overall_score'] * 100,
                    'rows': latest['rows']
                }
        
        return summary
    
    def _generate_ascii_chart(self, history: List[Dict]) -> str:
        """Gera gráfico ASCII de tendência"""
        if len(history) == 0:
            return "Sem dados"
        
        # Agrupa por layer
        layers = {}
        for entry in history:
            layer = entry['layer']
            if layer not in layers:
                layers[layer] = []
            layers[layer].append(entry['overall_score'] * 100)
        
        # Gera chart
        chart_lines = [
            "Qualidade por Layer (últimos checks)",
            "=" * 60,
            ""
        ]
        
        for layer, scores in layers.items():
            # Limita a últimos 20 pontos
            scores = scores[-20:]
            
            # Cria linha do gráfico
            chart_line = f"{layer.upper():6s} | "
            for score in scores:
                if score >= 95:
                    chart_line += "█"
                elif score >= 80:
                    chart_line += "▓"
                elif score >= 60:
                    chart_line += "▒"
                else:
                    chart_line += "░"
            
            avg_score = sum(scores) / len(scores)
            chart_line += f" | {avg_score:.1f}%"
            
            chart_lines.append(chart_line)
        
        chart_lines.extend([
            "",
            "Legenda: █ Excelente (≥95%)  ▓ Bom (≥80%)  ▒ Regular (≥60%)  ░ Ruim (<60%)",
            ""
        ])
        
        return '\n'.join(chart_lines)


if __name__ == "__main__":
    print("🧪 Testando Quality Dashboard...\n")
    
    dashboard = QualityDashboard()
    dashboard_path = dashboard.generate_dashboard(days=7)
    
    print(f"\n✅ Dashboard criado: {dashboard_path}")
    print(f"📂 Abra no navegador: file:///{dashboard_path.absolute()}")
