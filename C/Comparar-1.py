
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox
from collections import Counter
from pathlib import Path
import re

# ==========================================
# VENTANA Y SELECCIÓN DEL EXCEL
# ==========================================

root = tk.Tk()
root.withdraw()

archivo = filedialog.askopenfilename(
    title="Selecciona el Excel que quieres comparar",
    filetypes=[("Archivos Excel", "*.xlsx *.xls")]
)

if not archivo:
    messagebox.showinfo("Cancelado", "No has seleccionado ningún Excel.")
    raise SystemExit

# Preguntar si la primera fila contiene encabezados
tiene_encabezados = messagebox.askyesno(
    "Primera fila",
    "¿La primera fila contiene los encabezados de las columnas?"
)

# Leer Excel
try:
    df = pd.read_excel(
        archivo,
        sheet_name=0,
        header=None,
        dtype=object
    )
except Exception as e:
    messagebox.showerror("Error", str(e))
    raise SystemExit

if df.shape[1] < 3:
    messagebox.showerror(
        "Error",
        "El Excel debe tener al menos tres columnas (A, B y C)."
    )
    raise SystemExit

# ==========================================
# EXTRAER COLUMNAS B Y C
# ==========================================

fila_inicio = 1 if tiene_encabezados else 0

columna_b = df.iloc[fila_inicio:, 1].dropna().tolist()
columna_c = df.iloc[fila_inicio:, 2].dropna().tolist()

# Normalizar títulos para comparar
def normalizar(valor):
    texto = str(valor).strip()
    texto = re.sub(r"\s+", " ", texto)
    return texto.casefold()

def preparar(valores):
    resultado = {}

    for valor in valores:
        original = str(valor).strip()
        if not original:
            continue

        clave = normalizar(original)

        if clave not in resultado:
            resultado[clave] = {
                "Titulo": original,
                "Cantidad": 0
            }

        resultado[clave]["Cantidad"] += 1

    return resultado

datos_b = preparar(columna_b)
datos_c = preparar(columna_c)

claves_b = set(datos_b)
claves_c = set(datos_c)

# ==========================================
# COMPARACIONES
# ==========================================

coinciden = claves_b & claves_c
solo_b = claves_b - claves_c
solo_c = claves_c - claves_b

repetidos_b = {
    k: v for k, v in datos_b.items()
    if v["Cantidad"] > 1
}

repetidos_c = {
    k: v for k, v in datos_c.items()
    if v["Cantidad"] > 1
}

# ==========================================
# CREAR TABLAS
# ==========================================

tabla_coinciden = []

for k in sorted(coinciden):
    tabla_coinciden.append({
        "Título": datos_b[k]["Titulo"],
        "Veces en B": datos_b[k]["Cantidad"],
        "Veces en C": datos_c[k]["Cantidad"]
    })

tabla_solo_b = [
    {
        "Título": datos_b[k]["Titulo"],
        "Veces": datos_b[k]["Cantidad"]
    }
    for k in sorted(solo_b)
]

tabla_solo_c = [
    {
        "Título": datos_c[k]["Titulo"],
        "Veces": datos_c[k]["Cantidad"]
    }
    for k in sorted(solo_c)
]

tabla_repetidos_b = [
    {
        "Título": datos_b[k]["Titulo"],
        "Repeticiones": datos_b[k]["Cantidad"]
    }
    for k in sorted(repetidos_b)
]

tabla_repetidos_c = [
    {
        "Título": datos_c[k]["Titulo"],
        "Repeticiones": datos_c[k]["Cantidad"]
    }
    for k in sorted(repetidos_c)
]

# ==========================================
# RESUMEN
# ==========================================

resumen = [
    ["CONCEPTO", "RESULTADO"],
    ["Títulos diferentes en B", len(claves_b)],
    ["Títulos diferentes en C", len(claves_c)],
    ["Títulos que están en ambas", len(coinciden)],
    ["Títulos exclusivos de B", len(solo_b)],
    ["Títulos exclusivos de C", len(solo_c)],
    ["Títulos repetidos en B", len(repetidos_b)],
    ["Títulos repetidos en C", len(repetidos_c)],
    ["Total de registros en B", sum(v["Cantidad"] for v in datos_b.values())],
    ["Total de registros en C", sum(v["Cantidad"] for v in datos_c.values())]
]

df_resumen = pd.DataFrame(
    resumen[1:],
    columns=resumen[0]
)

# ==========================================
# GUARDAR NUEVO EXCEL
# ==========================================

nombre_salida = Path(archivo).stem + "_COMPARACION.xlsx"

salida = filedialog.asksaveasfilename(
    title="Guardar Excel de comparación",
    initialfile=nombre_salida,
    defaultextension=".xlsx",
    filetypes=[("Archivos Excel", "*.xlsx")]
)

if not salida:
    messagebox.showinfo("Cancelado", "No se ha guardado el resultado.")
    raise SystemExit

with pd.ExcelWriter(salida, engine="openpyxl") as writer:

    df_resumen.to_excel(
        writer,
        sheet_name="RESUMEN",
        index=False
    )

    pd.DataFrame(
        tabla_coinciden,
        columns=["Título", "Veces en B", "Veces en C"]
    ).to_excel(
        writer,
        sheet_name="COINCIDEN",
        index=False
    )

    pd.DataFrame(
        tabla_solo_b,
        columns=["Título", "Veces"]
    ).to_excel(
        writer,
        sheet_name="SOLO B",
        index=False
    )

    pd.DataFrame(
        tabla_solo_c,
        columns=["Título", "Veces"]
    ).to_excel(
        writer,
        sheet_name="SOLO C",
        index=False
    )

    pd.DataFrame(
        tabla_repetidos_b,
        columns=["Título", "Repeticiones"]
    ).to_excel(
        writer,
        sheet_name="REPETIDOS B",
        index=False
    )

    pd.DataFrame(
        tabla_repetidos_c,
        columns=["Título", "Repeticiones"]
    ).to_excel(
        writer,
        sheet_name="REPETIDOS C",
        index=False
    )

    # Formato de todas las hojas
    for hoja in writer.book.worksheets:
        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = hoja.dimensions

        for columna in hoja.columns:
            letra = columna[0].column_letter
            ancho = max(
                len(str(c.value or ""))
                for c in columna
            )
            hoja.column_dimensions[letra].width = min(ancho + 3, 60)

# ==========================================
# RESULTADO FINAL
# ==========================================

mensaje = (
    f"COMPARACIÓN FINALIZADA\n\n"
    f"Coinciden: {len(coinciden)}\n"
    f"Solo B: {len(solo_b)}\n"
    f"Solo C: {len(solo_c)}\n"
    f"Repetidos en B: {len(repetidos_b)}\n"
    f"Repetidos en C: {len(repetidos_c)}\n\n"
    f"Archivo guardado:\n{salida}"
)

messagebox.showinfo("Resultado", mensaje)

print(mensaje)
