import tkinter as tk
from tkinter import filedialog, messagebox
import os
import fitz
import pandas as pd
import google.generativeai as genai


# ---------------------------------------------------------------------
# ----------------------------- PROMPT --------------------------------
# ---------------------------------------------------------------------
PROMPT_BASE = """
Você é um especialista técnico em automatizadores de portões, controle de acesso e motores residenciais/industriais.

Regras obrigatórias:
- Preserve o FORMATO e a ESTRUTURA do texto original.
- Não resuma, não reorganize, não explique.
- Traduza mantendo estilo técnico.
- Utilize o glossário fornecido SEMPRE que houver um termo correspondente.
- Se um termo do glossário aparecer no texto, use exatamente a tradução correspondente.
- Mantenha listas, quebras de linha e numerações intactas.

Texto a traduzir:
{texto}

Glossário técnico:
{glossario}

Idioma destino: {idioma}
"""


# ---------------------------------------------------------------------
# ------------------------- FUNÇÕES CORE ------------------------------
# ---------------------------------------------------------------------
def configurar_api(key):
    genai.configure(api_key=key)

def extrair_pdf(caminho_pdf):
    doc = fitz.open(caminho_pdf)
    texto = ""
    for pagina in doc:
        texto += pagina.get_text()
    doc.close()
    return texto

def carregar_glossario(caminho):
    df = pd.read_excel(caminho)

    if not all(col in df.columns for col in ["PT", "EN", "ES"]):
        raise ValueError("O glossário deve possuir colunas: PT, EN, ES")

    linhas = []
    for _, row in df.iterrows():
        linhas.append(f"{row['PT']} -> EN: {row['EN']} | ES: {row['ES']}")

    return "\n".join(linhas)

def traduzir_texto(texto, glossario, idioma):
    prompt = PROMPT_BASE.format(
        texto=texto,
        glossario=glossario,
        idioma=idioma
    )

    model = genai.GenerativeModel("models/gemini-2.5-flash")
    resp = model.generate_content(prompt)
    return resp.text


def salvar_automatico(caminho_pdf, texto_original, texto_traduzido, idioma):
    pasta = os.path.dirname(caminho_pdf)
    nome_base = os.path.splitext(os.path.basename(caminho_pdf))[0]

    # arquivo com texto original extraído
    caminho_original = os.path.join(pasta, f"{nome_base}_original.txt")
    with open(caminho_original, "w", encoding="utf-8") as f:
        f.write(texto_original)

    # arquivo com tradução
    caminho_traduzido = os.path.join(pasta, f"{nome_base}_{idioma}.txt")
    with open(caminho_traduzido, "w", encoding="utf-8") as f:
        f.write(texto_traduzido)

    return caminho_original, caminho_traduzido



# ---------------------------------------------------------------------
# ----------------------------- INTERFACE ------------------------------
# ---------------------------------------------------------------------
class App:
    def __init__(self, master):
        self.master = master
        master.title("Tradutor Técnico – Automatizadores")

        tk.Label(master, text="API Key do Gemini:").pack()
        self.api_entry = tk.Entry(master, width=60, show="*")
        self.api_entry.pack()

        self.btn_pdf = tk.Button(master, text="Selecionar PDF", command=self.selecionar_pdf)
        self.btn_pdf.pack(pady=5)

        self.btn_glossario = tk.Button(master, text="Selecionar Glossário (.xlsx)", command=self.selecionar_glossario)
        self.btn_glossario.pack(pady=5)

        tk.Label(master, text="Idioma destino:").pack()
        self.idioma_var = tk.StringVar(master)
        self.idioma_var.set("EN")
        tk.OptionMenu(master, self.idioma_var, "EN", "ES").pack()

        self.btn_traduzir = tk.Button(master, text="Traduzir", command=self.executar)
        self.btn_traduzir.pack(pady=10)

        self.pdf = None
        self.glossario = None

    def selecionar_pdf(self):
        self.pdf = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if self.pdf:
            messagebox.showinfo("OK", f"PDF selecionado:\n{self.pdf}")

    def selecionar_glossario(self):
        self.glossario = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx")])
        if self.glossario:
            messagebox.showinfo("OK", f"Glossário selecionado:\n{self.glossario}")

    def executar(self):
        try:
            if not self.api_entry.get():
                messagebox.showerror("Erro", "API Key não informada.")
                return

            if not self.pdf or not self.glossario:
                messagebox.showerror("Erro", "Selecione o PDF e o glossário.")
                return

            configurar_api(self.api_entry.get())

            texto_original = extrair_pdf(self.pdf)
            glossario = carregar_glossario(self.glossario)
            idioma = self.idioma_var.get()

            texto_traduzido = traduzir_texto(texto_original, glossario, idioma)

            arq1, arq2 = salvar_automatico(self.pdf, texto_original, texto_traduzido, idioma)

            messagebox.showinfo("Finalizado", f"Arquivos salvos:\n{arq1}\n{arq2}")

        except Exception as e:
            messagebox.showerror("Erro", str(e))



# ---------------------------------------------------------------------
# ------------------------------ MAIN ---------------------------------
# ---------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
