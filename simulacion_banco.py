"""
╔══════════════════════════════════════════════════════════════════════╗
║         SIMULACIÓN DE COLAS M/M/1 — BANCO DE COLOMBIA               ║
║  Google Colab — Ejecutar celda por celda o "Run All"                 ║
╚══════════════════════════════════════════════════════════════════════╝

Instrucciones para Google Colab:
  1. Sube este archivo o pega el código en celdas separadas.
  2. Ejecuta con Runtime > Run All (Ctrl+F9).
  3. Los resultados se imprimen en cada celda.

Dependencias (ya disponibles en Colab):
  numpy, pandas — no requieren instalación adicional.
"""

# ════════════════════════════════════════════════════════════════════
# CELDA 1 — Importaciones y parámetros globales
# ════════════════════════════════════════════════════════════════════
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict
import warnings
warnings.filterwarnings("ignore")

# ── Parámetros del modelo ──────────────────────────────────────────
SEED             = 42          # Semilla para reproducibilidad
NUM_REPLICAS     = 10          # Cantidad de réplicas
HORA_OPERACION   = 8 * 60      # Jornada laboral en minutos (480 min)
UMBRAL_ESPERA    = 5.0         # Umbral de espera aceptable (min) — Punto 4

# Probabilidad de cada tipo de acción
PROB_RETIRO = 0.70
PROB_PAGO   = 0.30

# Tabla 1 & 2: media_servicio, media_llegada, probabilidad del subtipo
# NOTA: las medias son de la distribución exponencial (1/λ y 1/μ)
USER_TYPES = {
    "retiro": {
        "Rápido":    {"serv": 1, "arr": 1, "prob": 0.23},
        "Normal":    {"serv": 2, "arr": 2, "prob": 0.40},
        "Lento":     {"serv": 3, "arr": 3, "prob": 0.17},
        "Muy lento": {"serv": 4, "arr": 3, "prob": 0.20},
    },
    "pago": {
        "Rápido":    {"serv": 3, "arr": 1, "prob": 0.10},
        "Normal":    {"serv": 3, "arr": 2, "prob": 0.20},
        "Lento":     {"serv": 5, "arr": 3, "prob": 0.30},
        "Muy lento": {"serv": 7, "arr": 4, "prob": 0.40},
    }
}

# Configuraciones a comparar (Punto 5)
CONFIGS = {
    "Config A — 1 retiro, 2 pagos": {"retiro": 1, "pago": 2},
    "Config B — 2 retiros, 1 pago":  {"retiro": 2, "pago": 1},
}

print("✅ Celda 1 lista — Parámetros cargados.")
print(f"   Réplicas: {NUM_REPLICAS} | Jornada: {HORA_OPERACION} min | Umbral espera: {UMBRAL_ESPERA} min")

# ════════════════════════════════════════════════════════════════════
# CELDA 2 — Clase Cliente y función de simulación M/M/1
# ════════════════════════════════════════════════════════════════════

@dataclass
class Cliente:
    """Representa un cliente en el sistema de colas."""
    tipo_accion:       str    # 'retiro' o 'pago'
    tipo_usuario:      str    # 'Rápido', 'Normal', 'Lento', 'Muy lento'
    tiempo_llegada:    float  # minuto de llegada al banco
    tiempo_servicio:   float  # duración del servicio (exponencial)
    tiempo_inicio_serv: float = 0.0
    tiempo_salida:      float = 0.0

    @property
    def tiempo_espera(self) -> float:
        """Tiempo que el cliente espera en cola."""
        return max(0.0, self.tiempo_inicio_serv - self.tiempo_llegada)

    @property
    def tiempo_sistema(self) -> float:
        """Tiempo total del cliente en el sistema."""
        return self.tiempo_salida - self.tiempo_llegada


def simular_cajero_mm1(accion: str, duracion: float, rng) -> Dict:
    """
    Simula un único cajero M/M/1 para el tipo de acción dado.

    Parámetros
    ----------
    accion   : 'retiro' o 'pago'
    duracion : duración de la simulación en minutos
    rng      : generador numpy

    Retorna
    -------
    Dict con estadísticas del cajero.
    """
    tipos   = USER_TYPES[accion]
    nombres = list(tipos.keys())

    # ── Generar todos los eventos de llegada ──
    # Cada subtipo tiene su propia tasa de llegada (arr).
    # Se genera un flujo de Poisson por subtipo y se mezclan.
    todos_eventos = []
    for nombre in nombres:
        cfg = tipos[nombre]
        t   = 0.0
        while True:
            inter_llegada = rng.exponential(cfg["arr"])
            t += inter_llegada
            if t > duracion:
                break
            # Solo se agrega si el cliente "elige" esta caja
            # (ponderado por probabilidad del subtipo)
            if rng.random() < cfg["prob"]:
                t_servicio = rng.exponential(cfg["serv"])
                todos_eventos.append((t, nombre, t_servicio))

    # Ordenar por tiempo de llegada
    todos_eventos.sort(key=lambda x: x[0])

    # ── Procesar cola M/M/1 (un servidor, FIFO) ──
    tiempo_libre = 0.0   # momento en que el cajero queda disponible
    clientes_atendidos: List[Cliente] = []

    for t_llegada, tipo_usu, t_serv in todos_eventos:
        inicio  = max(t_llegada, tiempo_libre)   # el cliente espera si cajero ocupado
        salida  = inicio + t_serv
        # No atender clientes cuyo servicio terminaría mucho después del cierre
        if salida > duracion + 60:
            continue
        c = Cliente(
            tipo_accion        = accion,
            tipo_usuario       = tipo_usu,
            tiempo_llegada     = t_llegada,
            tiempo_servicio    = t_serv,
            tiempo_inicio_serv = inicio,
            tiempo_salida      = salida,
        )
        clientes_atendidos.append(c)
        tiempo_libre = salida

    # ── Calcular métricas del cajero ──
    if not clientes_atendidos:
        return {
            "n_total": 0, "n_retiro": 0, "n_pago": 0,
            "t_espera_prom": 0.0, "t_servicio_prom": 0.0,
            "t_sistema_prom": 0.0, "clientes": [],
        }

    esperas   = [c.tiempo_espera   for c in clientes_atendidos]
    servicios = [c.tiempo_servicio for c in clientes_atendidos]
    sistemas  = [c.tiempo_sistema  for c in clientes_atendidos]
    n_ret = sum(1 for c in clientes_atendidos if c.tipo_accion == "retiro")
    n_pag = sum(1 for c in clientes_atendidos if c.tipo_accion == "pago")

    return {
        "n_total":         len(clientes_atendidos),
        "n_retiro":        n_ret,
        "n_pago":          n_pag,
        "t_espera_prom":   float(np.mean(esperas)),
        "t_servicio_prom": float(np.mean(servicios)),
        "t_sistema_prom":  float(np.mean(sistemas)),
        "clientes":        clientes_atendidos,
    }


def ejecutar_replica(config_name: str, config: Dict, rng) -> Dict:
    """
    Ejecuta una réplica completa: crea todos los cajeros de la configuración
    y consolida las métricas.
    """
    resultados_cajeros = {}
    for accion, n_cajeros in config.items():
        for i in range(n_cajeros):
            key = f"{accion}_{i+1}"
            resultados_cajeros[key] = simular_cajero_mm1(accion, HORA_OPERACION, rng)

    total_retiro = sum(r["n_retiro"] for k, r in resultados_cajeros.items() if "retiro" in k)
    total_pago   = sum(r["n_pago"]   for k, r in resultados_cajeros.items() if "pago"   in k)

    esperas   = [r["t_espera_prom"]   for r in resultados_cajeros.values() if r["n_total"] > 0]
    servicios = [r["t_servicio_prom"] for r in resultados_cajeros.values() if r["n_total"] > 0]

    return {
        "config":            config_name,
        "cajeros":           resultados_cajeros,
        "total_retiro":      total_retiro,
        "total_pago":        total_pago,
        "total_usuarios":    total_retiro + total_pago,
        "t_espera_global":   float(np.mean(esperas))   if esperas   else 0.0,
        "t_servicio_global": float(np.mean(servicios)) if servicios else 0.0,
    }


print("✅ Celda 2 lista — Clases y funciones de simulación definidas.")

# ════════════════════════════════════════════════════════════════════
# CELDA 3 — Ejecutar 10 réplicas por configuración
# ════════════════════════════════════════════════════════════════════

rng = np.random.default_rng(SEED)
resultados_all: Dict[str, List[Dict]] = {cfg: [] for cfg in CONFIGS}

print("▶ Ejecutando simulaciones...")
for replica in range(1, NUM_REPLICAS + 1):
    for cfg_name, cfg in CONFIGS.items():
        res = ejecutar_replica(cfg_name, cfg, rng)
        resultados_all[cfg_name].append(res)
    print(f"   Réplica {replica:2d}/{NUM_REPLICAS} completada.")

print("✅ Celda 3 lista — Simulaciones completadas.\n")

# ════════════════════════════════════════════════════════════════════
# CELDA 4 — PUNTO 1: Cajero con menor y mayor tiempo de servicio
# ════════════════════════════════════════════════════════════════════

print("=" * 70)
print(" PUNTO 1 — CAJERO CON MENOR Y MAYOR TIEMPO PROMEDIO DE SERVICIO")
print("=" * 70)

for cfg_name in CONFIGS:
    replicas    = resultados_all[cfg_name]
    cajero_keys = list(replicas[0]["cajeros"].keys())

    stats_cajeros = {}
    for k in cajero_keys:
        tiempos = [
            r["cajeros"][k]["t_servicio_prom"]
            for r in replicas
            if r["cajeros"][k]["n_total"] > 0
        ]
        stats_cajeros[k] = float(np.mean(tiempos)) if tiempos else 0.0

    sorted_c = sorted(stats_cajeros.items(), key=lambda x: x[1])

    print(f"\n  Configuración: {cfg_name}")
    print(f"  {'Cajero':<20} {'T. Servicio Promedio (min)':>28}")
    print(f"  {'-'*20}   {'-'*26}")
    for k, v in sorted_c:
        print(f"  {k:<20} {v:>28.4f}")
    print(f"\n  ► MENOR tiempo de servicio: {sorted_c[0][0]}  → {sorted_c[0][1]:.4f} min")
    print(f"  ► MAYOR tiempo de servicio: {sorted_c[-1][0]} → {sorted_c[-1][1]:.4f} min")

# ════════════════════════════════════════════════════════════════════
# CELDA 5 — PUNTO 2: Promedio de usuarios de cada tipo
# ════════════════════════════════════════════════════════════════════

print("\n" + "=" * 70)
print(" PUNTO 2 — PROMEDIO DE USUARIOS POR TIPO EN TODOS LOS CAJEROS")
print("=" * 70)

summary_p2 = []
for cfg_name in CONFIGS:
    replicas    = resultados_all[cfg_name]
    prom_retiro = float(np.mean([r["total_retiro"] for r in replicas]))
    prom_pago   = float(np.mean([r["total_pago"]   for r in replicas]))
    total_prom  = prom_retiro + prom_pago
    summary_p2.append({
        "Configuración":   cfg_name,
        "Promedio Retiros": f"{prom_retiro:.2f}",
        "Promedio Pagos":   f"{prom_pago:.2f}",
        "Total Promedio":   f"{total_prom:.2f}",
    })
    print(f"\n  {cfg_name}")
    print(f"    • Usuarios de retiro (promedio) : {prom_retiro:.2f}")
    print(f"    • Usuarios de pago   (promedio) : {prom_pago:.2f}")
    print(f"    • Total promedio                : {total_prom:.2f}")

df_p2 = pd.DataFrame(summary_p2)
print(f"\n{df_p2.to_string(index=False)}")

# ════════════════════════════════════════════════════════════════════
# CELDA 6 — PUNTO 3: Total de usuarios por tipo en cada réplica
# ════════════════════════════════════════════════════════════════════

print("\n" + "=" * 70)
print(" PUNTO 3 — TOTAL DE USUARIOS POR TIPO EN CADA RÉPLICA")
print("=" * 70)

for cfg_name in CONFIGS:
    replicas = resultados_all[cfg_name]
    rows = []
    for i, r in enumerate(replicas, 1):
        rows.append({
            "Réplica": i,
            "Retiros": r["total_retiro"],
            "Pagos":   r["total_pago"],
            "Total":   r["total_usuarios"],
        })
    df_r = pd.DataFrame(rows)

    min_idx  = df_r["Total"].idxmin()
    min_row  = df_r.loc[min_idx]

    print(f"\n  {cfg_name}")
    print(df_r.to_string(index=False))
    print(f"\n  ► Réplica con MENOR cantidad de usuarios: "
          f"Réplica {int(min_row['Réplica'])} "
          f"(Retiros={int(min_row['Retiros'])}, "
          f"Pagos={int(min_row['Pagos'])}, "
          f"Total={int(min_row['Total'])})")

# ════════════════════════════════════════════════════════════════════
# CELDA 7 — PUNTO 4: ¿Es necesario un nuevo cajero?
# ════════════════════════════════════════════════════════════════════

print("\n" + "=" * 70)
print(f" PUNTO 4 — NECESIDAD DE NUEVO CAJERO (umbral = {UMBRAL_ESPERA} min)")
print("=" * 70)

for cfg_name in CONFIGS:
    replicas   = resultados_all[cfg_name]
    esperas    = [r["t_espera_global"] for r in replicas]
    prom_esp   = float(np.mean(esperas))
    std_esp    = float(np.std(esperas))
    max_esp    = float(np.max(esperas))
    min_esp    = float(np.min(esperas))

    decision = (
        "⚠ SUPERA el umbral → SE RECOMIENDA agregar un cajero."
        if prom_esp > UMBRAL_ESPERA
        else "✓ Dentro del umbral → No es necesario agregar cajero."
    )

    print(f"\n  {cfg_name}")
    print(f"    Espera promedio   : {prom_esp:.4f} min")
    print(f"    Desv. estándar    : {std_esp:.4f} min")
    print(f"    Mínima réplica    : {min_esp:.4f} min")
    print(f"    Máxima réplica    : {max_esp:.4f} min")
    print(f"    Decisión          : {decision}")

# ════════════════════════════════════════════════════════════════════
# CELDA 8 — PUNTO 5: Configuración óptima
# ════════════════════════════════════════════════════════════════════

print("\n" + "=" * 70)
print(" PUNTO 5 — CONFIGURACIÓN ÓPTIMA DE CAJEROS")
print("=" * 70)

comparacion = {}
rows_p5 = []
for cfg_name in CONFIGS:
    replicas   = resultados_all[cfg_name]
    prom_esp   = float(np.mean([r["t_espera_global"]   for r in replicas]))
    prom_srv   = float(np.mean([r["t_servicio_global"] for r in replicas]))
    prom_tot   = float(np.mean([r["total_usuarios"]    for r in replicas]))
    prom_ret   = float(np.mean([r["total_retiro"]      for r in replicas]))
    prom_pag   = float(np.mean([r["total_pago"]        for r in replicas]))
    comparacion[cfg_name] = prom_esp
    rows_p5.append({
        "Configuración":        cfg_name,
        "T. Espera Prom (min)": round(prom_esp, 4),
        "T. Servicio Prom (min)":round(prom_srv, 4),
        "Usuarios Retiro":      round(prom_ret, 2),
        "Usuarios Pago":        round(prom_pag, 2),
        "Total Usuarios":       round(prom_tot, 2),
    })

df_p5 = pd.DataFrame(rows_p5)
print(f"\n{df_p5.to_string(index=False)}")

mejor   = min(comparacion, key=comparacion.get)
detalle = CONFIGS[mejor]
print(f"\n  ★ CONFIGURACIÓN RECOMENDADA:\n    {mejor}")
print(f"    → {detalle['retiro']} cajero(s) exclusivos para RETIROS")
print(f"    → {detalle['pago']}  cajero(s) exclusivos para PAGOS")
print(f"    → Tiempo de espera promedio: {comparacion[mejor]:.4f} min")

# ════════════════════════════════════════════════════════════════════
# CELDA 9 — RESUMEN EJECUTIVO FINAL
# ════════════════════════════════════════════════════════════════════

print("\n" + "=" * 70)
print(" RESUMEN EJECUTIVO — 10 RÉPLICAS")
print("=" * 70)

resumen = []
for cfg_name in CONFIGS:
    replicas = resultados_all[cfg_name]
    cajero_keys = list(replicas[0]["cajeros"].keys())

    cajero_stats = {}
    for k in cajero_keys:
        ts = [r["cajeros"][k]["t_servicio_prom"] for r in replicas if r["cajeros"][k]["n_total"] > 0]
        cajero_stats[k] = np.mean(ts) if ts else 0.0
    min_caj = min(cajero_stats, key=cajero_stats.get)
    max_caj = max(cajero_stats, key=cajero_stats.get)

    resumen.append({
        "Configuración":           cfg_name,
        "Usuarios retiro (prom)":  round(np.mean([r["total_retiro"] for r in replicas]), 2),
        "Usuarios pago (prom)":    round(np.mean([r["total_pago"]   for r in replicas]), 2),
        "T. espera global (min)":  round(np.mean([r["t_espera_global"]   for r in replicas]), 4),
        "T. servicio global (min)":round(np.mean([r["t_servicio_global"] for r in replicas]), 4),
        "Cajero más rápido":       f"{min_caj} ({cajero_stats[min_caj]:.3f} min)",
        "Cajero más lento":        f"{max_caj} ({cajero_stats[max_caj]:.3f} min)",
    })

df_resumen = pd.DataFrame(resumen).T
df_resumen.columns = [f"Cfg {i+1}" for i in range(len(CONFIGS))]
print(f"\n{df_resumen.to_string()}")

print("\n" + "=" * 70)
print(" FIN DE LA SIMULACIÓN")
print("=" * 70)
