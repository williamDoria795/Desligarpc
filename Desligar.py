import os
import sys
import tkinter as tk
from tkinter import messagebox, ttk
import datetime
import threading
import time

# --- Variáveis Globais ---
countdown_thread = None
stop_countdown = False
countdown_label = None
countdown_toplevel = None # Novo: Referência para a janela de contagem regressiva

# --- Funções para Ações de Desligamento/Reinício/Suspensão/Hibernação ---

def executar_acao(acao_escolhida, segundos_para_acao):
    """
    Executa o comando de sistema para a ação escolhida (desligar, reiniciar, suspender, hibernar).
    """
    comando = ""
    if sys.platform == "win32":
        if acao_escolhida == "Desligar":
            comando = f"shutdown -s -t {segundos_para_acao}"
        elif acao_escolhida == "Reiniciar":
            comando = f"shutdown -r -t {segundos_para_acao}"
        elif acao_escolhida == "Suspender":
            comando = "rundll32.exe powrprof.dll,SetSuspendState 0,1,0" if segundos_para_acao <= 0 else ""
            if comando == "":
                messagebox.showwarning("Aviso", "Agendamento de suspensão ou hibernação com tempo não é diretamente suportado por este script no Windows.\n"
                                             "A ação será imediata.")
                comando = "rundll32.exe powrprof.dll,SetSuspendState 0,1,0"
                segundos_para_acao = 0
        elif acao_escolhida == "Hibernar":
            comando = "shutdown -h" if segundos_para_acao <= 0 else ""
            if comando == "":
                messagebox.showwarning("Aviso", "Agendamento de suspensão ou hibernação com tempo não é diretamente suportado por este script no Windows.\n"
                                             "A ação será imediata.")
                comando = "shutdown -h"
                segundos_para_acao = 0
    else:
        messagebox.showwarning("Aviso", f"O agendamento para {acao_escolhida} é otimizado para Windows.\n"
                                         "Em Linux/macOS, os comandos são diferentes e geralmente requerem 'sudo'.\n"
                                         f"Sugestão para {acao_escolhida}: sudo shutdown -h +{segundos_para_acao // 60} (desligar) ou sudo shutdown -r +{segundos_para_acao // 60} (reiniciar).")
        return

    if comando:
        os.system(comando)
        if segundos_para_acao > 0:
            messagebox.showinfo("Sucesso", f"{acao_escolhida} agendado para daqui a {segundos_para_acao} segundos.")
        elif acao_escolhida in ["Desligar", "Reiniciar"]:
            messagebox.showinfo("Sucesso", f"{acao_escolhida} será executado imediatamente.")
        print(f"Comando executado: {comando}")
    else:
        messagebox.showerror("Erro", "Não foi possível determinar o comando para a ação escolhida.")


def iniciar_contador_regressivo(acao_escolhida, segundos_para_acao):
    """
    Inicia um contador regressivo em uma thread separada para exibir avisos e atualizar o rótulo.
    """
    global stop_countdown, countdown_toplevel, countdown_label
    stop_countdown = False

    # Cria a janela de contagem regressiva
    if countdown_toplevel is None or not countdown_toplevel.winfo_exists():
        countdown_toplevel = tk.Toplevel(root)
        countdown_toplevel.title("Contagem Regressiva")
        countdown_toplevel.geometry("300x80+10+10") # Posição inicial (x+10, y+10)
        countdown_toplevel.attributes("-topmost", True) # Mantém a janela no topo

        # layout e cor de fundo
        countdown_frame = tk.Frame(countdown_toplevel, bg="#34495E", bd=2, relief="solid")
        countdown_frame.pack(expand=True, fill="both")

        countdown_label = tk.Label(countdown_frame, text="", bg="#34495E", fg="#FFD700", font=("Arial", 14, "bold"))
        countdown_label.pack(expand=True)

        # Botão para fechar a janela de contagem regressiva
        close_button = tk.Button(countdown_frame, text="X", command=lambda: countdown_toplevel.destroy(),
                                  bg="#E74C3C", fg="white", font=("Arial", 8, "bold"), relief="flat")

    def countdown():
        nonlocal segundos_para_acao
        tempo_restante = segundos_para_acao
        
        while tempo_restante > 0 and not stop_countdown:
            horas = tempo_restante // 3600
            minutos = (tempo_restante % 3600) // 60
            segundos = tempo_restante % 60
            
            countdown_text = f"{horas:02d}h {minutos:02d}m {segundos:02d}s para {acao_escolhida.lower()}"
            root.after(0, countdown_label.config, {'text': countdown_text}) # Atualiza a GUIA na thread principal

            if tempo_restante == 600: # 600 segundos = 10 minutos
                messagebox.showwarning("Aviso de Agendamento",
                                       f"Faltam 10 minutos para o computador {acao_escolhida.lower()}.")
            time.sleep(1)
            tempo_restante -= 1

        if not stop_countdown:
            root.after(0, countdown_label.config, {'text': "Ação em breve...", 'fg': "#2ECC71"}) # Verde para ação final

            
            # Fechar a janela de contagem regressiva após um pequeno atraso, se a ação for executada
            if countdown_toplevel and countdown_toplevel.winfo_exists():
                root.after(3000, countdown_toplevel.destroy) # Fecha após 3 segundos
            print(f"Contagem regressiva para {acao_escolhida} finalizada.")
        else:
            root.after(0, countdown_label.config, {'text': "Contagem regressiva cancelada.", 'fg': "#E74C3C"}) # Vermelho para cancelamento
            if countdown_toplevel and countdown_toplevel.winfo_exists():
                root.after(3000, countdown_toplevel.destroy) # Fecha após 3 segundos

    if segundos_para_acao > 0 and acao_escolhida not in ["Suspender", "Hibernar"]:
        global countdown_thread
        countdown_thread = threading.Thread(target=countdown)
        countdown_thread.daemon = True
        countdown_thread.start()
    else:
        # Se não há agendamento com tempo, garante que a janela de contagem seja fechada
        if countdown_toplevel and countdown_toplevel.winfo_exists():
            countdown_toplevel.destroy()


def agendar_acao():
    """
    Agenda a ação (desligar, reiniciar, suspender, hibernar) com base nas opções selecionadas.
    Prioridade: Data Específica > Horário Específico > Horas/Minutos.
    """
    acao_escolhida = combo_acao.get()
    if not acao_escolhida:
        messagebox.showerror("Erro de Seleção", "Por favor, escolha uma ação (Desligar, Reiniciar, Suspender, Hibernar).")
        return

    global stop_countdown
    stop_countdown = True # Para qualquer contagem regressiva anterior
    if countdown_thread and countdown_thread.is_alive():
        countdown_thread.join(timeout=1) # Espera a thread parar de forma limpa

    # Garante que a janela de contagem regressiva esteja fechada antes de um novo agendamento
    global countdown_toplevel
    if countdown_toplevel and countdown_toplevel.winfo_exists():
        countdown_toplevel.destroy()

    try:
        horas_relativas_str = entry_horas_relativas.get()
        minutos_relativos_str = entry_minutos_relativas.get()
        data_especifica_str = entry_data_especifica.get()
        horario_especifico_str = entry_horario_especifico.get()

        segundos_para_acao = 0
        mensagem_agendamento = ""
        
        agora = datetime.datetime.now()

        if data_especifica_str and horario_especifico_str:
            try:
                data_limpa = data_especifica_str.replace("/", "")
                horario_limpo = horario_especifico_str.replace(":", "")

                if len(data_limpa) != 8 or len(horario_limpo) != 4:
                    raise ValueError("Formato de Data ou Horário Inválido.")

                data_part = datetime.datetime.strptime(data_limpa, "%d%m%Y").date()
                hora_part = datetime.datetime.strptime(horario_limpo, "%H%M").time()
                data_hora_alvo = datetime.datetime.combine(data_part, hora_part)

                if data_hora_alvo <= agora:
                    messagebox.showerror("Erro de Entrada", "A data e horário especificados já passaram. Por favor, insira um momento futuro.")
                    return

                diferenca = data_hora_alvo - agora
                segundos_para_acao = int(diferenca.total_seconds())
                mensagem_agendamento = f"{acao_escolhida} agendado para {data_especifica_str} às {horario_especifico_str} ({segundos_para_acao} segundos)."

            except ValueError:
                messagebox.showerror("Erro de Entrada", "Formato de Data ou Horário Inválido.\n"
                                                        "Data deve ser DD/MM/AAAA (ex: 31/12/2025).\n"
                                                        "Horário deve ser HH:MM (ex: 14:30).")
                return
            
        elif horario_especifico_str:
            try:
                horario_limpo = horario_especifico_str.replace(":", "")
                if len(horario_limpo) != 4:
                    raise ValueError("Formato de Horário Inválido.")

                hora_desejada_h, hora_desejada_m = int(horario_limpo[:2]), int(horario_limpo[2:])
                
                if not (0 <= hora_desejada_h <= 23 and 0 <= hora_desejada_m <= 59):
                    messagebox.showerror("Erro de Entrada", "O horário específico deve estar no formato HH:MM (ex: 12:30). Horas entre 00 e 23, minutos entre 00 e 59.")
                    return

                horario_alvo = agora.replace(hour=hora_desejada_h, minute=hora_desejada_m, second=0, microsecond=0)

                if horario_alvo < agora:
                    horario_alvo += datetime.timedelta(days=1)

                diferenca = horario_alvo - agora
                segundos_para_acao = int(diferenca.total_seconds())

                if segundos_para_acao < 0:
                    messagebox.showerror("Erro de Cálculo", "Não foi possível calcular o tempo para o horário específico. Verifique a entrada.")
                    return

                mensagem_agendamento = f"{acao_escolhida} agendado para as {horario_especifico_str} de {'amanhã' if horario_alvo.day != agora.day else 'hoje'} ({segundos_para_acao} segundos)."

            except ValueError:
                messagebox.showerror("Erro de Entrada", "O horário específico deve estar no formato HH:MM (ex: 12:30).")
                return
            
        else:
            horas_relativas = int(horas_relativas_str) if horas_relativas_str else 0
            minutos_relativos = int(minutos_relativos_str) if minutos_relativos_str else 0
            
            if horas_relativas < 0 or minutos_relativos < 0:
                messagebox.showerror("Erro de Entrada", "Horas e minutos não podem ser valores negativos.")
                return

            segundos_das_horas = horas_relativas * 3600
            segundos_dos_minutos = minutos_relativos * 60
            segundos_para_acao = segundos_das_horas + segundos_dos_minutos

            mensagem_agendamento = f"{acao_escolhida} agendado para {horas_relativas}h e {minutos_relativos}min a partir de agora ({segundos_para_acao} segundos)."

        if segundos_para_acao <= 0:
            resposta = messagebox.askyesno("Aviso", f"Tempo para {acao_escolhida} agendado é 0 segundos ou negativo. O computador {acao_escolhida.lower()}á imediatamente. Deseja continuar?")
            if not resposta:
                return
            
        if (acao_escolhida == "Suspender" or acao_escolhida == "Hibernar") and segundos_para_acao > 0:
            messagebox.showwrning("Aviso", f"O agendamento com tempo para '{acao_escolhida}' não é suportado diretamente por este script. "
                                             "A ação será tentada imediatamente.")
            segundos_para_acao = 0

        if segundos_para_acao > 0:
            iniciar_contador_regressivo(acao_escolhida, segundos_para_acao)
            messagebox.showinfo("Agendamento", mensagem_agendamento)
        else:
            # Se a ação for imediata, garante que a janela de contagem seja fechada
            if countdown_toplevel and countdown_toplevel.winfo_exists():
                countdown_toplevel.destroy()
            
        executar_acao(acao_escolhida, segundos_para_acao)
        
    except ValueError as ve:
        messagebox.showerror("Erro de Entrada", f"Erro de formato: {ve}\nPor favor, preencha as opções corretamente.")
    except Exception as e:
        messagebox.showerror("Erro Inesperado", f"Ocorreu um erro: {e}")
        print(f"Erro: {e}")

def cancelar_acao():
    """
    Cancela qualquer desligamento/reinício de sistema agendado (principalmente para Windows).
    """
    global stop_countdown, countdown_toplevel
    stop_countdown = True
    if countdown_thread and countdown_thread.is_alive():
        countdown_thread.join(timeout=1) # Espera a thread parar de forma limpa

    if sys.platform == "win32":
        comando_cancelar = "shutdown -a"
        os.system(comando_cancelar)
        messagebox.showinfo("Cancelado", "Qualquer desligamento ou reinício agendado foi cancelado.")
        print(f"Comando de cancelamento executado: {comando_cancelar}")
    else:
        messagebox.showwarning("Aviso", "O comando 'shutdown -a' é específico do Windows.\n"
                                         "Para Linux/macOS, o cancelamento pode exigir 'sudo shutdown -c' (se suportado) "
                                         "ou matar o processo agendado, dependendo de como foi agendado.")
        print("Comando de cancelamento não executado em sistemas não-Windows.")
    
    if countdown_toplevel and countdown_toplevel.winfo_exists():
        countdown_toplevel.destroy() # Fecha a janela de contagem regressiva ao cancelar

def on_acao_select(event):
    """
    Desabilita/habilita campos de entrada de tempo para suspender/hibernar.
    Adiciona animação ao selecionar uma opção.
    """
    selected_acao = combo_acao.get()
    
    original_border_color = style.lookup("TCombobox", "bordercolor", state=["readonly"])
    style.configure("TCombobox", bordercolor="#1ABC9C")
    root.after(150, lambda: style.configure("TCombobox", bordercolor=original_border_color))

    if selected_acao in ["Suspender", "Hibernar"]:
        entry_horas_relativas.config(state='disabled', bg="gray40")
        entry_minutos_relativas.config(state='disabled', bg="gray40")
        entry_data_especifica.config(state='disabled', bg="gray40")
        entry_horario_especifico.config(state='disabled', bg="gray40")
        messagebox.showinfo("Aviso", f"Ação '{selected_acao}' geralmente é imediata. "
                                     "As opções de agendamento por tempo foram desabilitadas.")
    else:
        entry_horas_relativas.config(state='normal', bg="gray20")
        entry_minutos_relativas.config(state='normal', bg="gray20")
        entry_data_especifica.config(state='normal', bg="gray20")
        entry_horario_especifico.config(state='normal', bg="gray20")

# --- Eventos de Hover (passar o mouse) para os botões ---
def on_enter(event):
    event.widget.config(bg=event.widget.cget('activebackground'))

def on_leave(event):
    if event.widget['text'] == "Agendar":
        event.widget.config(bg="#27AE60")
    elif event.widget['text'] == "Cancelar":
        event.widget.config(bg="#C0392B")

# --- Funções de Animação para Campos de Entrada ---
def on_entry_focus_in(event):
    """Muda a cor da borda ao focar no campo."""
    event.widget.config(highlightbackground="#1ABC9C", highlightcolor="#1ABC9C")

def on_entry_focus_out(event):
    """Retorna a cor da borda ao desfocar do campo."""
    event.widget.config(highlightbackground=input_bg, highlightcolor=input_bg)

# --- Funções de Máscara de Entrada ---
def format_time_input(event):
    """Formata o campo de horário para HH:MM."""
    current_text = event.widget.get().replace(":", "")
    new_text = ""
    
    if event.keysym == "BackSpace" or event.keysym == "Delete":
        return

    for i, char in enumerate(current_text):
        if not char.isdigit():
            event.widget.delete(i, i+1)
            return

        if i < 2:
            new_text += char
        elif i == 2:
            new_text += ":" + char
        else:
            new_text += char

    event.widget.delete(0, tk.END)
    event.widget.insert(0, new_text[:5])

def format_date_input(event):
    """Formata o campo de data para DD/MM/AAAA."""
    current_text = event.widget.get().replace("/", "")
    new_text = ""

    if event.keysym == "BackSpace" or event.keysym == "Delete":
        return

    for i, char in enumerate(current_text):
        if not char.isdigit():
            event.widget.delete(i, i+1)
            return

        if i < 2:
            new_text += char
        elif i == 2:
            new_text += "/" + char
        elif i == 4:
            new_text += "/" + char
        else:
            new_text += char
            
    event.widget.delete(0, tk.END)
    event.widget.insert(0, new_text[:10])


# --- Configuração da Interface Gráfica (Tkinter) ---
root = tk.Tk()
root.title("Agendar Ação do Sistema")
root.geometry("500x630")
root.resizable(False, False)

root.configure(bg="#2C3E50")
default_fg = "#ECF0F1"
input_bg = "#34495E"

style = ttk.Style()
style.theme_use('clam')
style.configure("TCombobox",
                fieldbackground=input_bg,
                background="#34495E",
                foreground=default_fg,
                selectbackground="#1ABC9C",
                selectforeground="white",
                bordercolor="#1ABC9C",
                arrowcolor=default_fg,
                padding=5
               )
style.map('TCombobox',
          fieldbackground=[('readonly', input_bg)],
          background=[('readonly', "#34495E")]
          )

label_font = ("Arial", 11, "bold")
label_bg = "#2C3E50"
label_fg = default_fg

entry_font = ("Arial", 11)
entry_fg = default_fg
entry_insert_bg = "#1ABC9C"

button_font = ("Arial", 11, "bold")
button_relief = "raised"
button_bd = 3

# --- Opção de Ação (Desligar, Reiniciar, Suspender, Hibernar) ---
tk.Label(root, text="--- Escolha a Ação ---", bg=label_bg, fg=label_fg, font=label_font).pack(pady=(20, 10))
opcoes_acao = ["Desligar", "Reiniciar", "Suspender", "Hibernar"]
combo_acao = ttk.Combobox(root, values=opcoes_acao, state="readonly", width=25, font=entry_font)
combo_acao.set("Desligar")
combo_acao.pack(pady=5)
combo_acao.bind("<<ComboboxSelected>>", on_acao_select)


# --- Seção de Agendamento por Tempo Relativo ---
tk.Label(root, text="--- Agendar em (a partir de agora) ---", bg=label_bg, fg=label_fg, font=label_font).pack(pady=(20, 10))

time_relative_frame = tk.Frame(root, bg=label_bg)
time_relative_frame.pack(pady=5)

tk.Label(time_relative_frame, text="Horas:", bg=label_bg, fg=label_fg, font=entry_font).pack(side=tk.LEFT, padx=(0, 5))
entry_horas_relativas = tk.Entry(time_relative_frame, bg=input_bg, fg=entry_fg, insertbackground=entry_insert_bg, width=8, justify='center', font=entry_font,
                                 highlightbackground=input_bg, highlightcolor=input_bg, highlightthickness=2, bd=0)
entry_horas_relativas.pack(side=tk.LEFT, padx=(0, 20))
entry_horas_relativas.insert(0, "0")
entry_horas_relativas.bind("<FocusIn>", on_entry_focus_in)
entry_horas_relativas.bind("<FocusOut>", on_entry_focus_out)


tk.Label(time_relative_frame, text="Minutos:", bg=label_bg, fg=label_fg, font=entry_font).pack(side=tk.LEFT, padx=(0, 5))
entry_minutos_relativas = tk.Entry(time_relative_frame, bg=input_bg, fg=entry_fg, insertbackground=entry_insert_bg, width=8, justify='center', font=entry_font,
                                   highlightbackground=input_bg, highlightcolor=input_bg, highlightthickness=2, bd=0)
entry_minutos_relativas.pack(side=tk.LEFT)
entry_minutos_relativas.insert(0, "0")
entry_minutos_relativas.bind("<FocusIn>", on_entry_focus_in)
entry_minutos_relativas.bind("<FocusOut>", on_entry_focus_out)


ttk.Separator(root, orient='horizontal').pack(fill='x', padx=50, pady=20)


# --- Seção de Agendamento por Data e Horário Específicos ---
tk.Label(root, text="--- Agendar em Data e Horário Específicos ---", bg=label_bg, fg=label_fg, font=label_font).pack(pady=(10, 10))

datetime_specific_frame = tk.Frame(root, bg=label_bg)
datetime_specific_frame.pack(pady=5)

tk.Label(datetime_specific_frame, text="Data (DD/MM/AAAA):", bg=label_bg, fg=label_fg, font=entry_font).pack(side=tk.LEFT, padx=(0, 5))
entry_data_especifica = tk.Entry(datetime_specific_frame, bg=input_bg, fg=entry_fg, insertbackground=entry_insert_bg, width=15, justify='center', font=entry_font,
                                 highlightbackground=input_bg, highlightcolor=input_bg, highlightthickness=2, bd=0)
entry_data_especifica.pack(side=tk.LEFT, padx=(0, 20))
entry_data_especifica.bind("<FocusIn>", on_entry_focus_in)
entry_data_especifica.bind("<FocusOut>", on_entry_focus_out)
entry_data_especifica.bind("<KeyRelease>", format_date_input)


tk.Label(datetime_specific_frame, text="Horário (HH:MM):", bg=label_bg, fg=label_fg, font=entry_font).pack(side=tk.LEFT, padx=(0, 5))
entry_horario_especifico = tk.Entry(datetime_specific_frame, bg=input_bg, fg=entry_fg, insertbackground=entry_insert_bg, width=10, justify='center', font=entry_font,
                                    highlightbackground=input_bg, highlightcolor=input_bg, highlightthickness=2, bd=0)
entry_horario_especifico.pack(side=tk.LEFT)
entry_horario_especifico.bind("<FocusIn>", on_entry_focus_in)
entry_horario_especifico.bind("<FocusOut>", on_entry_focus_out)
entry_horario_especifico.bind("<KeyRelease>", format_time_input)




# --- Frame para os Botões de Ação (lado a lado) ---
button_frame = tk.Frame(root, bg="#2C3E50")
button_frame.pack(pady=20) # Aumentado o padding superior para compensar o rótulo removido

button_agendar = tk.Button(button_frame, text="Agendar", command=agendar_acao,
                            bg="#27AE60", fg="white",
                            font=button_font, relief=button_relief, bd=button_bd,
                            activebackground="#1ABC9C", activeforeground="white")
button_agendar.pack(side=tk.LEFT, padx=15, ipadx=10, ipady=5)

button_cancelar = tk.Button(button_frame, text="Cancelar", command=cancelar_acao,
                            bg="#C0392B", fg="white",
                            font=button_font, relief=button_relief, bd=button_bd,
                            activebackground="#E74C3C", activeforeground="white")
button_cancelar.pack(side=tk.LEFT, padx=15, ipadx=10, ipady=5)

# --- Bindings para o efeito de hover ---
button_agendar.bind("<Enter>", on_enter)
button_agendar.bind("<Leave>", on_leave)

button_cancelar.bind("<Enter>", on_enter)
button_cancelar.bind("<Leave>", on_leave)


root.mainloop()
