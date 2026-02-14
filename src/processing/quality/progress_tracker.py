"""
Progress Tracker Module
Tracks and displays progress during long-running operations
"""

import numpy as np
from datetime import datetime


class ProgressTracker:
    """Rastreador de progresso com updates a cada N minutos"""
    
    def __init__(self, total_steps: int, interval_minutes: int = 15):
        """
        Args:
            total_steps: Número total de etapas do processo
            interval_minutes: Intervalo em minutos para mostrar progresso
        """
        self.total_steps = total_steps
        self.current_step = 0
        self.start_time = datetime.now()
        self.last_update = self.start_time
        self.interval_minutes = interval_minutes
        self.step_times = []
        
    def update(self, step_name: str):
        """Atualiza progresso e mostra mensagem se passou intervalo"""
        self.current_step += 1
        now = datetime.now()
        step_duration = (now - self.last_update).total_seconds()
        self.step_times.append(step_duration)
        
        # Calcula tempo decorrido
        elapsed = now - self.start_time
        elapsed_minutes = elapsed.total_seconds() / 60
        
        # Verifica se passou o intervalo
        time_since_last = (now - self.last_update).total_seconds() / 60
        
        if time_since_last >= self.interval_minutes or self.current_step == self.total_steps:
            self._show_progress(elapsed_minutes, step_name)
            self.last_update = now
    
    def _show_progress(self, elapsed_minutes: float, current_step: str):
        """Mostra mensagem de progresso detalhada"""
        progress_pct = (self.current_step / self.total_steps) * 100
        
        # Estima tempo restante baseado em média dos passos
        if len(self.step_times) > 0:
            avg_step_time = np.mean(self.step_times)
            remaining_steps = self.total_steps - self.current_step
            estimated_remaining = (avg_step_time * remaining_steps) / 60  # em minutos
        else:
            estimated_remaining = 0
        
        print("\n" + "="*60)
        print(f"[DADOS] PROGRESSO DATA QUALITY - {datetime.now().strftime('%H:%M:%S')}")
        print("="*60)
        print(f"[OK] Concluído: {self.current_step}/{self.total_steps} etapas ({progress_pct:.1f}%)")
        print(f"[TEMPO]  Tempo decorrido: {elapsed_minutes:.1f} minutos")
        print(f"[AGUARDE] Tempo estimado restante: {estimated_remaining:.1f} minutos")
        print(f"⚙ Etapa atual: {current_step}")
        
        # Barra de progresso visual
        bar_length = 40
        filled = int(bar_length * progress_pct / 100)
        bar = "█" * filled + "░" * (bar_length - filled)
        print(f"[{bar}] {progress_pct:.1f}%")
        print("="*60 + "\n")
    
    def get_elapsed_time(self) -> float:
        """Retorna tempo decorrido em minutos"""
        elapsed = datetime.now() - self.start_time
        return elapsed.total_seconds() / 60
    
    def get_estimated_remaining(self) -> float:
        """Retorna tempo estimado restante em minutos"""
        if len(self.step_times) == 0:
            return 0.0
        
        avg_step_time = np.mean(self.step_times)
        remaining_steps = self.total_steps - self.current_step
        return (avg_step_time * remaining_steps) / 60
