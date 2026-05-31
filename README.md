# 🏦 Simulación de Colas M/M/1 — Banco de Colombia

Simulación de colas para optimizar la asignación de cajeros en operaciones de **pagos y retiros**, usando el modelo **M/M/1** con 10 réplicas de una jornada de 8 horas.

---

## 📁 Estructura del proyecto

```
banco_proyecto/
├── simulacion_banco.py   # Código principal de la simulación
└── README.md             # Este archivo
```

---

## ⚙️ Requisitos

- Python 3.8 o superior
- Librerías:

```bash
pip install numpy pandas
```

---

## ▶️ Cómo ejecutar

```bash
python simulacion_banco.py
```

El script imprime los resultados de los 5 puntos directamente en la terminal.

---

## 📐 Modelo

Cada cajero se simula como un sistema **M/M/1**:

| Parámetro | Valor |
|-----------|-------|
| Jornada | 8 horas (480 min) |
| Réplicas | 10 |
| Distribución llegadas | Exponencial |
| Distribución servicio | Exponencial |
| Disciplina de cola | FIFO |
| Servidores por cajero | 1 |

### Tipos de usuario y parámetros

#### Retiros (70 % de usuarios)

| Tipo | Media servicio (min) | Media llegada (min) | Probabilidad |
|------|----------------------|----------------------|-------------|
| Rápido | 1 | 1 | 0.23 |
| Normal | 2 | 2 | 0.40 |
| Lento | 3 | 3 | 0.17 |
| Muy lento | 4 | 3 | 0.20 |

#### Pagos / Consignaciones (30 % de usuarios)

| Tipo | Media servicio (min) | Media llegada (min) | Probabilidad |
|------|----------------------|----------------------|-------------|
| Rápido | 3 | 1 | 0.10 |
| Normal | 3 | 2 | 0.20 |
| Lento | 5 | 3 | 0.30 |
| Muy lento | 7 | 4 | 0.40 |

---

## 📊 Configuraciones evaluadas

| Config | Cajeros retiro | Cajeros pago |
|--------|----------------|--------------|
| **A** | 1 | 2 |
| **B** | 2 | 1 |

---

## 📋 Puntos resueltos

1. **Cajero más rápido y más lento** — por tiempo promedio de servicio entre réplicas.
2. **Promedio de usuarios por tipo** — retiro y pago en la totalidad de cajeros.
3. **Total de usuarios por réplica** — y réplica con menor carga.
4. **¿Agregar un cajero?** — comparando la espera promedio global contra un umbral de 5 min.
5. **Configuración óptima** — cuántos cajeros deben ser de retiro y cuántos de pago.

---

## 📌 Resultados principales

| Indicador | Config A | Config B |
|-----------|----------|----------|
| Cajero más rápido | retiro_1 → 1.96 min | retiro_2 → 1.91 min |
| Cajero más lento | pago_1 → 4.40 min | pago_1 → 4.32 min |
| Usuarios retiro (prom) | 263 | 522 |
| Usuarios pago (prom) | 246 | 124 |
| Espera promedio global | 94.37 min ⚠️ | 60.20 min ⚠️ |

### ✅ Recomendación

> **Config B — 2 cajeros para retiros, 1 para pagos** es la configuración óptima con los recursos actuales.
> Sin embargo, ambas configuraciones superan el umbral de espera aceptable (5 min), por lo que **se recomienda incorporar un cuarto cajero**.

---

## 🔁 Reproducibilidad

La semilla del generador aleatorio está fijada en `SEED = 42`. Cambiarla producirá resultados distintos pero igualmente válidos estadísticamente.
