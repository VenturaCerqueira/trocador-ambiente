import sys
import os
import subprocess
import re
import platform
import webbrowser
import json
import toml
import xml.etree.ElementTree as ET
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QMessageBox,
    QFileDialog, QTextEdit, QFrame, QComboBox,
    QStackedWidget, QSizePolicy, QSpacerItem, QGridLayout,
    QProgressBar, QGroupBox, QScrollArea
)
from PyQt6.QtGui import QFont, QIcon, QDesktopServices
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve, QTimer, QUrl

# Instalar as bibliotecas para usar a funcionalidade de PDF e TOML:
# pip install reportlab
# pip install toml

# --- Funções de Lógica ---
def trocar_versao_php(versao, log_widget):
    caminho_bin_php_72 = "/usr/bin/php7.2"
    caminho_bin_php_82 = "/usr/bin/php8.2"
    caminho_link_simbolico = "/usr/bin/php"
    log_widget.append(f"Tentando trocar a versão do PHP para {versao}...")
    try:
        if os.path.exists(caminho_link_simbolico):
            os.remove(caminho_link_simbolico)
        if versao == "7.2":
            os.symlink(caminho_bin_php_72, caminho_link_simbolico)
        elif versao == "8.2":
            os.symlink(caminho_bin_php_82, caminho_link_simbolico)
        else:
            log_widget.append(f"Erro: Versão '{versao}' não suportada.")
            return False
        log_widget.append(f"Versão do PHP alterada com sucesso para {versao}.")
        return True
    except (OSError, PermissionError) as e:
        log_widget.append(f"Erro de permissão: {e}\nVocê precisa de permissões de administrador.")
        return False

def detect_project_type(project_path):
    """
    Detecta o tipo de projeto com base na presença de arquivos e diretórios-chave.
    Retorna uma tupla (linguagem, framework) ou (None, None) se não for detectado.
    """
    try:
        if not os.path.isdir(project_path):
            return None, None
            
        if os.path.exists(os.path.join(project_path, '.git')):
            # Detecção de projetos PHP
            if os.path.exists(os.path.join(project_path, 'artisan')):
                return "PHP", "Laravel"
            if os.path.exists(os.path.join(project_path, 'composer.json')):
                return "PHP", "Composer"
            
            # Detecção de projetos Python
            if os.path.exists(os.path.join(project_path, 'pyproject.toml')):
                return "Python", "Poetry"
            if os.path.exists(os.path.join(project_path, 'Pipfile')):
                return "Python", "Pipenv"
            if os.path.exists(os.path.join(project_path, 'manage.py')):
                return "Python", "Django"
            if os.path.exists(os.path.join(project_path, 'requirements.txt')):
                return "Python", "pip"
            
            # Detecção de projetos Node.js
            if os.path.exists(os.path.join(project_path, 'package.json')):
                return "Node.js", "npm"

            # Detecção de projetos Go
            if os.path.exists(os.path.join(project_path, 'go.mod')):
                return "Go", "Go Modules"

            # Detecção de projetos Rust
            if os.path.exists(os.path.join(project_path, 'Cargo.toml')):
                return "Rust", "Cargo"

            # Detecção de projetos Ruby
            if os.path.exists(os.path.join(project_path, 'Gemfile')):
                return "Ruby", "Bundler"

            # Detecção de projetos Java
            if os.path.exists(os.path.join(project_path, 'pom.xml')):
                return "Java", "Maven"
            
    except Exception as e:
        return None, None
    return None, None

def get_installed_php_version():
    try:
        result = subprocess.run(['php', '-v'], capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
        match = re.search(r'PHP (\d+\.\d+\.\d+)', result.stdout)
        return match.group(1) if match else "Versão não encontrada."
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "PHP não instalado."

def get_installed_python_version():
    try:
        result = subprocess.run(['python3', '--version'], capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
        match = re.search(r'Python (\d+\.\d+\.\d+)', result.stdout)
        return match.group(1) if match else "Versão não encontrada."
    except (subprocess.CalledProcessError, FileNotFoundError):
        try:
            result = subprocess.run(['python', '--version'], capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
            match = re.search(r'Python (\d+\.\d+\.\d+)', result.stdout)
            return match.group(1) if match else "Versão não encontrada."
        except (subprocess.CalledProcessError, FileNotFoundError):
            return "Python não instalado."

def get_installed_nodejs_version():
    try:
        result = subprocess.run(['node', '-v'], capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
        match = re.search(r'v(\d+\.\d+\.\d+)', result.stdout)
        return match.group(1) if match else "Versão não encontrada."
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "Node.js não instalado."

def get_required_php_version(project_path):
    composer_path = os.path.join(project_path, 'composer.json')
    try:
        if os.path.exists(composer_path):
            with open(composer_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if 'require' in data and 'php' in data['require']:
                return data['require']['php']
    except (json.JSONDecodeError, KeyError, FileNotFoundError):
        pass
    return "Versão não especificada."

def get_required_python_version(project_path):
    pyproject_path = os.path.join(project_path, 'pyproject.toml')
    try:
        if os.path.exists(pyproject_path):
            with open(pyproject_path, 'r', encoding='utf-8') as f:
                data = toml.load(f)
            if 'tool' in data and 'poetry' in data['tool'] and 'dependencies' in data['tool']['poetry'] and 'python' in data['tool']['poetry']['dependencies']:
                return data['tool']['poetry']['dependencies']['python']
    except (toml.TomlDecodeError, KeyError, FileNotFoundError):
        pass
    
    requirements_path = os.path.join(project_path, 'requirements.txt')
    try:
        if os.path.exists(requirements_path):
            with open(requirements_path, 'r', encoding='utf-8') as f:
                for line in f.readlines():
                    match = re.search(r'python[<>= ]*(\d+\.\d+)', line)
                    if match:
                        return f"=={match.group(1)}"
    except FileNotFoundError:
        pass
    
    return "Versão não especificada."

def get_required_nodejs_version(project_path):
    package_path = os.path.join(project_path, 'package.json')
    try:
        if os.path.exists(package_path):
            with open(package_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if 'engines' in data and 'node' in data['engines']:
                return data['engines']['node']
    except (json.JSONDecodeError, KeyError, FileNotFoundError):
        pass
    return "Versão não especificada."

# --- Worker Thread para Processos Demorados ---
class Worker(QThread):
    finished = pyqtSignal(str, bool, str)
    log_output = pyqtSignal(str)

    def __init__(self, command, project_path=None):
        super().__init__()
        self.command = command
        self.project_path = project_path

    def run(self):
        try:
            process = subprocess.Popen(
                self.command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=self.project_path,
                encoding='utf-8',
                errors='replace'
            )
            
            stdout, stderr = process.communicate()
            
            self.log_output.emit(stdout)
            
            if process.returncode == 0:
                self.finished.emit(stdout, True, stderr)
            else:
                self.finished.emit(stdout, False, stderr)
        except FileNotFoundError:
            self.finished.emit("", False, f"Comando '{self.command[0]}' não encontrado. Verifique a instalação e o PATH.")
        except Exception as e:
            self.finished.emit("", False, f"Erro inesperado: {e}")

# --- Classes de Telas (Widgets) ---
class TelaGitClone(QWidget):
    project_cloned = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.save_path_input = QLineEdit()
        self.repo_url_input = QLineEdit()
        self.cloned_project_path = None
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # UI da tela
        content_layout = QVBoxLayout()
        content_layout.setSpacing(15)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        title_label = QLabel("Clonar Repositório Git 🔗")
        title_label.setObjectName("titleLabel")
        content_layout.addWidget(title_label)
        
        repo_input_layout = QHBoxLayout()
        repo_url_label = QLabel("URL do Repositório:")
        repo_input_layout.addWidget(repo_url_label)
        self.repo_url_input.setPlaceholderText("https://github.com/user/repo.git")
        repo_input_layout.addWidget(self.repo_url_input)
        content_layout.addLayout(repo_input_layout)
        
        path_input_layout = QHBoxLayout()
        path_label = QLabel("Diretório de Destino:")
        path_input_layout.addWidget(path_label)
        self.save_path_input.setPlaceholderText("Diretório para salvar o projeto")
        self.save_path_input.setReadOnly(True)
        path_input_layout.addWidget(self.save_path_input)
        btn_browse = QPushButton("Procurar...")
        btn_browse.clicked.connect(self.browse_directory)
        path_input_layout.addWidget(btn_browse)
        content_layout.addLayout(path_input_layout)

        self.btn_clone = QPushButton("Clonar Projeto")
        self.btn_clone.clicked.connect(self.on_git_clone)
        content_layout.addWidget(self.btn_clone)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setVisible(False)
        content_layout.addWidget(self.progress_bar)

        self.actions_widget = QWidget()
        actions_layout = QHBoxLayout(self.actions_widget)
        actions_layout.setContentsMargins(0, 10, 0, 0)
        btn_open_folder = QPushButton("📂 Abrir Pasta do Projeto")
        btn_open_folder.clicked.connect(self.open_project_folder)
        btn_open_vscode = QPushButton("💻 Abrir no VS Code")
        btn_open_vscode.clicked.connect(self.open_in_vscode)
        actions_layout.addWidget(btn_open_folder)
        actions_layout.addWidget(btn_open_vscode)
        self.actions_widget.setVisible(False)
        content_layout.addWidget(self.actions_widget)

        content_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        log_frame = QFrame()
        log_frame.setObjectName("logFrame")
        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(10, 10, 10, 10)
        log_layout.addWidget(QLabel("Log de Status:"))
        log_layout.addWidget(self.log_widget)
        
        main_layout.addLayout(content_layout)
        main_layout.addWidget(log_frame)
        
    def browse_directory(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Selecione a Pasta de Destino")
        if folder_path:
            self.save_path_input.setText(folder_path)

    def on_git_clone(self):
        self.log_widget.clear()
        repo_url = self.repo_url_input.text()
        save_path = self.save_path_input.text()
        if not repo_url or not save_path:
            QMessageBox.warning(self, "Aviso", "Preencha a URL e o diretório de destino.")
            return

        self.actions_widget.setVisible(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.btn_clone.setEnabled(False)
        self.log_widget.append(f"Iniciando clone de {repo_url}...")
        repo_name = os.path.basename(repo_url).replace('.git', '')
        self.cloned_project_path = os.path.join(save_path, repo_name)
        
        command = ["git", "clone", repo_url, self.cloned_project_path]
        self.worker = Worker(command)
        self.worker.log_output.connect(self.log_widget.append)
        self.worker.finished.connect(self.on_git_clone_finished)
        self.worker.start()

    def on_git_clone_finished(self, output, success, error):
        self.progress_bar.setVisible(False)
        self.btn_clone.setEnabled(True)
        self.log_widget.append("--- Fim da Execução ---")

        if success:
            self.progress_bar.setValue(100)
            self.log_widget.append("Clone concluído com sucesso!")
            QMessageBox.information(self, "Sucesso", "Repositório clonado com sucesso!")
            self.actions_widget.setVisible(True)
            self.project_cloned.emit(self.cloned_project_path)
        else:
            self.log_widget.append("Falha no clone!")
            self.log_widget.append(error)
            QMessageBox.critical(self, "Erro de Git", f"Falha ao clonar o repositório.\nDetalhes do erro:\n{error}")
            self.cloned_project_path = None

    def open_project_folder(self):
        if not self.cloned_project_path: return
        try:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.cloned_project_path))
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível abrir a pasta:\n{e}")

    def open_in_vscode(self):
        if not self.cloned_project_path: return
        try:
            is_windows = platform.system() == "Windows"
            subprocess.run(["code", self.cloned_project_path], check=True, shell=is_windows)
        except FileNotFoundError:
            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.Icon.Warning)
            msg_box.setWindowTitle("VS Code não encontrado")
            msg_box.setText("O comando 'code' não foi encontrado no PATH do seu sistema.")
            msg_box.setInformativeText("Deseja abrir a página de download do Visual Studio Code para instalá-lo?")
            msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if msg_box.exec() == QMessageBox.StandardButton.Yes:
                webbrowser.open('https://code.visualstudio.com/download')
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível abrir o VS Code:\n{e}")

class TelaGitPull(QWidget):
    def __init__(self):
        super().__init__()
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.project_path_input = QLineEdit()
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # UI da tela
        content_layout = QVBoxLayout()
        content_layout.setSpacing(15)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title_label = QLabel("Atualizar Repositório (Git Pull) 📥")
        title_label.setObjectName("titleLabel")
        content_layout.addWidget(title_label)

        path_input_layout = QHBoxLayout()
        path_label = QLabel("Diretório do Projeto:")
        path_input_layout.addWidget(path_label)
        self.project_path_input.setPlaceholderText("Diretório do projeto para atualizar")
        self.project_path_input.setReadOnly(True)
        btn_browse = QPushButton("Procurar...")
        btn_browse.clicked.connect(self.browse_directory)
        path_input_layout.addWidget(self.project_path_input)
        path_input_layout.addWidget(btn_browse)
        content_layout.addLayout(path_input_layout)

        self.btn_pull = QPushButton("Puxar Atualizações (Git Pull)")
        self.btn_pull.clicked.connect(self.on_git_pull)
        self.btn_pull.setEnabled(False)
        content_layout.addWidget(self.btn_pull)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setVisible(False)
        content_layout.addWidget(self.progress_bar)

        self.actions_widget = QWidget()
        actions_layout = QHBoxLayout(self.actions_widget)
        actions_layout.setContentsMargins(0, 10, 0, 0)
        btn_open_folder = QPushButton("📂 Abrir Pasta do Projeto")
        btn_open_folder.clicked.connect(self.open_project_folder)
        btn_open_vscode = QPushButton("💻 Abrir no VS Code")
        btn_open_vscode.clicked.connect(self.open_in_vscode)
        actions_layout.addWidget(btn_open_folder)
        actions_layout.addWidget(btn_open_vscode)
        self.actions_widget.setVisible(False)
        content_layout.addWidget(self.actions_widget)

        content_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        
        log_frame = QFrame()
        log_frame.setObjectName("logFrame")
        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(10, 10, 10, 10)
        log_layout.addWidget(QLabel("Log de Status:"))
        log_layout.addWidget(self.log_widget)
        
        main_layout.addLayout(content_layout)
        main_layout.addWidget(log_frame)

    def browse_directory(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Selecione a Pasta do Projeto")
        if folder_path:
            self.project_path_input.setText(folder_path)
            self.log_widget.clear()
            if os.path.isdir(os.path.join(folder_path, ".git")):
                self.actions_widget.setVisible(True)
                self.btn_pull.setEnabled(True)
            else:
                self.actions_widget.setVisible(False)
                self.btn_pull.setEnabled(False)
                QMessageBox.warning(self, "Aviso", "O diretório selecionado não é um repositório Git válido.")

    def on_git_pull(self):
        self.log_widget.clear()
        project_path = self.project_path_input.text()
        if not project_path:
            QMessageBox.warning(self, "Aviso", "Selecione o diretório do projeto.")
            return

        if not os.path.isdir(os.path.join(project_path, ".git")):
            QMessageBox.warning(self, "Aviso", "O diretório selecionado não é um repositório Git válido.")
            return

        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.btn_pull.setEnabled(False)
        self.log_widget.append(f"Iniciando atualização de {project_path}...")

        command = ["git", "pull"]
        self.worker = Worker(command, project_path=project_path)
        self.worker.log_output.connect(self.log_widget.append)
        self.worker.finished.connect(self.on_git_pull_finished)
        self.worker.start()

    def on_git_pull_finished(self, output, success, error):
        self.progress_bar.setVisible(False)
        self.btn_pull.setEnabled(True)
        self.log_widget.append("--- Fim da Execução ---")

        if success:
            self.progress_bar.setValue(100)
            self.log_widget.append("Atualização concluída com sucesso!")
            self.log_widget.append(output)
            QMessageBox.information(self, "Sucesso", "Projeto atualizado com sucesso!")
        else:
            self.log_widget.append("Falha na atualização!")
            self.log_widget.append(error)
            QMessageBox.critical(self, "Erro de Git", f"Falha ao atualizar o projeto.\nDetalhes do erro:\n{error}")

    def open_project_folder(self):
        project_path = self.project_path_input.text()
        if not project_path: return
        try:
            QDesktopServices.openUrl(QUrl.fromLocalFile(project_path))
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível abrir a pasta:\n{e}")

    def open_in_vscode(self):
        project_path = self.project_path_input.text()
        if not project_path: return
        try:
            is_windows = platform.system() == "Windows"
            subprocess.run(["code", project_path], check=True, shell=is_windows)
        except FileNotFoundError:
            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.Icon.Warning)
            msg_box.setWindowTitle("VS Code não encontrado")
            msg_box.setText("O comando 'code' não foi encontrado no PATH do seu sistema.")
            msg_box.setInformativeText("Deseja abrir a página de download do Visual Studio Code para instalá-lo?")
            msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if msg_box.exec() == QMessageBox.StandardButton.Yes:
                webbrowser.open('https://code.visualstudio.com/download')
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Não foi possível abrir o VS Code:\n{e}")

class TelaVisualizarCommits(QWidget):
    def __init__(self):
        super().__init__()
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.project_path_input = QLineEdit()
        self.commits_log = []
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # UI da tela
        content_layout = QVBoxLayout()
        content_layout.setSpacing(15)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title_label = QLabel("Visualizar Commits 📜")
        title_label.setObjectName("titleLabel")
        content_layout.addWidget(title_label)

        path_input_layout = QHBoxLayout()
        path_label = QLabel("Diretório do Projeto:")
        path_input_layout.addWidget(path_label)
        self.project_path_input.setPlaceholderText("Diretório do projeto Git")
        self.project_path_input.setReadOnly(True)
        btn_browse = QPushButton("Procurar...")
        btn_browse.clicked.connect(self.browse_directory)
        path_input_layout.addWidget(self.project_path_input)
        path_input_layout.addWidget(btn_browse)
        content_layout.addLayout(path_input_layout)

        btn_layout = QHBoxLayout()
        self.btn_view_commits = QPushButton("Ver Histórico de Commits")
        self.btn_view_commits.clicked.connect(self.on_view_commits)
        self.btn_view_commits.setEnabled(False)
        self.btn_download_pdf = QPushButton("Baixar PDF")
        self.btn_download_pdf.clicked.connect(self.on_download_pdf)
        self.btn_download_pdf.setEnabled(False)
        btn_layout.addWidget(self.btn_view_commits)
        btn_layout.addWidget(self.btn_download_pdf)
        content_layout.addLayout(btn_layout)

        content_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        
        log_frame = QFrame()
        log_frame.setObjectName("logFrame")
        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(10, 10, 10, 10)
        log_layout.addWidget(QLabel("Log de Status:"))
        log_layout.addWidget(self.log_widget)
        
        main_layout.addLayout(content_layout)
        main_layout.addWidget(log_frame)

    def browse_directory(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Selecione a Pasta do Projeto")
        if folder_path:
            self.project_path_input.setText(folder_path)
            self.btn_download_pdf.setEnabled(False)
            self.log_widget.clear()
            if os.path.isdir(os.path.join(folder_path, ".git")):
                self.btn_view_commits.setEnabled(True)
            else:
                self.btn_view_commits.setEnabled(False)
                QMessageBox.warning(self, "Aviso", "O diretório selecionado não é um repositório Git válido.")

    def on_view_commits(self):
        self.log_widget.clear()
        project_path = self.project_path_input.text()
        if not project_path:
            QMessageBox.warning(self, "Aviso", "Selecione o diretório do projeto.")
            return

        if not os.path.isdir(os.path.join(project_path, ".git")):
            QMessageBox.warning(self, "Aviso", "O diretório selecionado não é um repositório Git válido.")
            return

        self.log_widget.append(f"Buscando histórico de commits para {project_path}...")
        self.btn_view_commits.setEnabled(False)
        self.btn_download_pdf.setEnabled(False)
        self.commits_log = []

        command = ["git", "log", "--pretty=format:%h|%an|%ar|%s", "--max-count=50"]
        self.worker = Worker(command, project_path=project_path)
        self.worker.log_output.connect(self.log_widget.append)
        self.worker.finished.connect(self.on_view_commits_finished)
        self.worker.start()

    def on_view_commits_finished(self, output, success, error):
        self.btn_view_commits.setEnabled(True)
        self.log_widget.append("--- Histórico de Commits ---")
        if success:
            self.commits_log = []
            for line in output.strip().split('\n'):
                parts = line.split('|')
                if len(parts) == 4:
                    self.commits_log.append(parts)
            
            # Usando HTML para exibição
            html_content = "<table border=1 cellpadding=5 cellspacing=0 style='border-collapse:collapse; width:100%; table-layout:fixed;'>"
            html_content += "<tr><th style='background-color:#2c3e50; color:white;'>Hash</th><th style='background-color:#2c3e50; color:white;'>Autor</th><th style='background-color:#2c3e50; color:white;'>Data</th><th style='background-color:#2c3e50; color:white;'>Mensagem</th></tr>"
            
            for commit in self.commits_log:
                html_content += f"<tr><td>{commit[0]}</td><td>{commit[1]}</td><td>{commit[2]}</td><td>{commit[3]}</td></tr>"

            html_content += "</table>"
            self.log_widget.setHtml(html_content)
            self.log_widget.append("--- Fim do Histórico ---")

            self.btn_download_pdf.setEnabled(True)
        else:
            self.log_widget.append("Falha ao buscar o histórico de commits!")
            self.log_widget.append(error)
            self.commits_log = []

    def on_download_pdf(self):
        if not self.commits_log:
            QMessageBox.warning(self, "Aviso", "Não há commits para exportar.")
            return
        
        pdf_path, _ = QFileDialog.getSaveFileName(self, "Salvar Log de Commits", "commits.pdf", "PDF Files (*.pdf)")
        if not pdf_path:
            return
            
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.fonts import addMapping
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.lib import colors

            doc = SimpleDocTemplate(pdf_path, pagesize=letter)
            
            try:
                pdfmetrics.registerFont(TTFont('DejaVuSans', 'DejaVuSans.ttf'))
                addMapping('DejaVuSans', 0, 0, 'DejaVuSans')
                font_name = 'DejaVuSans'
            except:
                font_name = 'Helvetica'
            
            # Estilos para os parágrafos dentro da tabela
            styles = getSampleStyleSheet()
            table_message_style = styles['Normal']
            table_message_style.fontName = font_name
            
            data = [
                [
                    Paragraph("<b>Hash</b>", styles['Normal']), 
                    Paragraph("<b>Autor</b>", styles['Normal']), 
                    Paragraph("<b>Data</b>", styles['Normal']), 
                    Paragraph("<b>Mensagem</b>", styles['Normal'])
                ]
            ]

            for commit in self.commits_log:
                message_para = Paragraph(commit[3], table_message_style)
                data.append([commit[0], commit[1], commit[2], message_para])
            
            table_style = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), font_name),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#3e5264')),
                ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#4a637c')),
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ])
            
            table = Table(data, colWidths=[60, 80, 80, 280])
            table.setStyle(table_style)
            
            story = [
                Paragraph("Histórico de Commits", styles['Title']),
                Spacer(1, 12),
                table
            ]

            doc.build(story)
            QMessageBox.information(self, "Sucesso", f"PDF salvo em:\n{pdf_path}")

        except ImportError:
            QMessageBox.critical(self, "Erro de dependência", "A biblioteca 'reportlab' não está instalada. Execute 'pip install reportlab' para habilitar esta função.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Falha ao gerar o PDF: {e}")

class TelaPHP(QWidget):
    def __init__(self):
        super().__init__()
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.current_version_label = QLabel("Versão instalada atualmente: N/A")
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # UI da tela
        content_layout = QVBoxLayout()
        content_layout.setSpacing(15)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        php_label = QLabel("Trocar Versão do PHP ⚙️")
        php_label.setObjectName("titleLabel")
        content_layout.addWidget(php_label)
        
        # Novo campo para exibir a versão atual
        self.current_version_label.setObjectName("infoLabel")
        content_layout.addWidget(self.current_version_label)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_php72 = QPushButton("PHP 7.2")
        btn_php72.clicked.connect(lambda: self.on_trocar_versao("7.2"))
        btn_php82 = QPushButton("PHP 8.2")
        btn_php82.clicked.connect(lambda: self.on_trocar_versao("8.2"))
        btn_layout.addWidget(btn_php72)
        btn_layout.addWidget(btn_php82)
        content_layout.addLayout(btn_layout)
        content_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        
        log_frame = QFrame()
        log_frame.setObjectName("logFrame")
        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(10, 10, 10, 10)
        log_layout.addWidget(QLabel("Log de Status:"))
        log_layout.addWidget(self.log_widget)
        
        main_layout.addLayout(content_layout)
        main_layout.addWidget(log_frame)
        
    def refresh_php_version(self):
        """Atualiza o label com a versão atual do PHP."""
        version = get_installed_php_version()
        self.current_version_label.setText(f"Versão instalada atualmente: {version}")

    def on_trocar_versao(self, versao):
        self.log_widget.clear()
        if trocar_versao_php(versao, self.log_widget):
            QMessageBox.information(self, "Sucesso", f"Versão do PHP alterada para {versao}.")
        else:
            QMessageBox.critical(self, "Erro", "Falha ao trocar a versão do PHP. Verifique as permissões.")
        self.refresh_php_version()

class TelaDependencias(QWidget):
    def __init__(self):
        super().__init__()
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.language_combo = QComboBox()
        self.framework_combo = QComboBox()
        self.project_path_input = QLineEdit()
        self.installed_version_label = QLabel("Versão instalada: N/A")
        self.required_version_label = QLabel("Versão necessária: N/A")
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # UI da tela
        content_layout = QVBoxLayout()
        content_layout.setSpacing(15)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        lang_label = QLabel("Gerenciar Ambiente e Dependências 📦")
        lang_label.setObjectName("titleLabel")
        content_layout.addWidget(lang_label)

        path_input_layout = QHBoxLayout()
        path_label = QLabel("Diretório do Projeto:")
        path_input_layout.addWidget(path_label)
        self.project_path_input.setPlaceholderText("Selecione o diretório do projeto")
        self.project_path_input.setReadOnly(True)
        btn_browse_deps = QPushButton("Procurar...")
        btn_browse_deps.clicked.connect(self.browse_directory)
        path_input_layout.addWidget(self.project_path_input)
        path_input_layout.addWidget(btn_browse_deps)
        content_layout.addLayout(path_input_layout)
        
        version_group = QGroupBox("Informações de Versão")
        version_layout = QVBoxLayout(version_group)
        version_layout.addWidget(self.installed_version_label)
        version_layout.addWidget(self.required_version_label)
        content_layout.addWidget(version_group)
        
        lang_layout = QGridLayout()
        lang_layout.addWidget(QLabel("Linguagem:"), 0, 0)
        self.language_combo.addItems(["Selecione...", "PHP", "Python", "Node.js", "Go", "Rust", "Ruby", "Java"])
        self.language_combo.currentIndexChanged.connect(self.update_framework_options)
        lang_layout.addWidget(self.language_combo, 0, 1)
        content_layout.addLayout(lang_layout)

        framework_layout = QGridLayout()
        framework_layout.addWidget(QLabel("Framework:"), 0, 0)
        self.framework_combo.addItem("Selecione...")
        self.framework_combo.setEnabled(False)
        framework_layout.addWidget(self.framework_combo, 0, 1)
        content_layout.addLayout(framework_layout)

        btn_layout = QHBoxLayout()
        btn_verify = QPushButton("🔍 Verificar")
        btn_verify.clicked.connect(self.verify_dependencies)
        btn_install = QPushButton("🚀 Instalar Dependências")
        btn_install.clicked.connect(self.on_install_dependencies)
        btn_layout.addWidget(btn_verify)
        btn_layout.addWidget(btn_install)
        content_layout.addLayout(btn_layout)
        
        content_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        
        log_frame = QFrame()
        log_frame.setObjectName("logFrame")
        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(10, 10, 10, 10)
        log_layout.addWidget(QLabel("Log de Status:"))
        log_layout.addWidget(self.log_widget)
        
        main_layout.addLayout(content_layout)
        main_layout.addWidget(log_frame)

    def update_framework_options(self, index):
        selected_lang = self.language_combo.currentText()
        self.framework_combo.clear()
        self.framework_combo.addItem("Selecione...")
        self.framework_combo.setEnabled(True)
        if selected_lang == "PHP":
            self.framework_combo.addItems(["Laravel", "Composer", "Symfony", "CodeIgniter"])
        elif selected_lang == "Python":
            self.framework_combo.addItems(["Django", "Flask", "Poetry", "Pipenv", "pip"])
        elif selected_lang == "Node.js":
            self.framework_combo.addItems(["npm", "Yarn", "pnpm"])
        elif selected_lang == "Go":
            self.framework_combo.addItem("Go Modules")
        elif selected_lang == "Rust":
            self.framework_combo.addItem("Cargo")
        elif selected_lang == "Ruby":
            self.framework_combo.addItem("Bundler")
        elif selected_lang == "Java":
            self.framework_combo.addItem("Maven")
        elif selected_lang == "Selecione...":
            self.framework_combo.setEnabled(False)

    def on_project_cloned(self, project_path):
        self.project_path_input.setText(project_path)
        self.detect_and_set_project(project_path)

    def browse_directory(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Selecione a Pasta do Projeto")
        if folder_path:
            self.project_path_input.setText(folder_path)
            self.detect_and_set_project(folder_path)

    def detect_and_set_project(self, project_path):
        self.log_widget.clear()
        language, framework = detect_project_type(project_path)
        if language and framework:
            self.log_widget.append(f"Projeto detectado: {language} ({framework})")
            
            index_lang = self.language_combo.findText(language)
            if index_lang >= 0:
                self.language_combo.setCurrentIndex(index_lang)
            
            self.update_framework_options(self.language_combo.currentIndex())
            index_framework = self.framework_combo.findText(framework)
            if index_framework >= 0:
                self.framework_combo.setCurrentIndex(index_framework)
        else:
            self.log_widget.append("Tipo de projeto não detectado.")
            self.language_combo.setCurrentIndex(0)
        self.verify_dependencies()

    def verify_dependencies(self):
        project_path = self.project_path_input.text()
        if not project_path:
            self.installed_version_label.setText("Versão instalada: N/A")
            self.required_version_label.setText("Versão necessária: N/A")
            return

        language = self.language_combo.currentText()
        if language == "PHP":
            self.installed_version_label.setText(f"Versão instalada: {get_installed_php_version()}")
            self.required_version_label.setText(f"Versão necessária: {get_required_php_version(project_path)}")
        elif language == "Python":
            self.installed_version_label.setText(f"Versão instalada: {get_installed_python_version()}")
            self.required_version_label.setText(f"Versão necessária: {get_required_python_version(project_path)}")
        elif language == "Node.js":
            self.installed_version_label.setText(f"Versão instalada: {get_installed_nodejs_version()}")
            self.required_version_label.setText(f"Versão necessária: {get_required_nodejs_version(project_path)}")
        else:
            self.installed_version_label.setText("Versão instalada: N/A")
            self.required_version_label.setText("Versão necessária: N/A")
        
        self.log_widget.append("Verificação de versões concluída.")

    def on_install_dependencies(self):
        project_path = self.project_path_input.text()
        if not project_path:
            QMessageBox.warning(self, "Aviso", "Selecione o diretório do projeto.")
            return

        language = self.language_combo.currentText()
        framework = self.framework_combo.currentText()
        
        self.log_widget.clear()
        self.log_widget.append(f"Iniciando instalação de dependências para {language} ({framework})...")

        command = None
        if language == "PHP":
            command = ["composer", "install"]
        elif language == "Python":
            if framework in ["Django", "Flask", "pip"]:
                command = ["pip", "install", "-r", "requirements.txt"]
            elif framework == "Poetry":
                command = ["poetry", "install"]
            elif framework == "Pipenv":
                command = ["pipenv", "install"]
        elif language == "Node.js":
            command = ["npm", "install"]
            if framework == "Yarn":
                command = ["yarn", "install"]
            elif framework == "pnpm":
                command = ["pnpm", "install"]
        elif language == "Go":
            command = ["go", "mod", "tidy"]
        elif language == "Rust":
            command = ["cargo", "build"]
        elif language == "Ruby":
            command = ["bundle", "install"]
        elif language == "Java":
            command = ["mvn", "install"]
        
        if command:
            self.worker = Worker(command, project_path=project_path)
            self.worker.log_output.connect(self.log_widget.append)
            self.worker.finished.connect(self.on_install_finished)
            self.worker.start()
        else:
            QMessageBox.warning(self, "Aviso", "Linguagem e/ou framework não suportado para instalação.")

    def on_install_finished(self, output, success, error):
        if success:
            self.log_widget.append("Instalação de dependências concluída com sucesso!")
            self.log_widget.append(output)
            QMessageBox.information(self, "Sucesso", "Dependências instaladas com sucesso!")
        else:
            self.log_widget.append("Falha na instalação de dependências!")
            self.log_widget.append(error)
            QMessageBox.critical(self, "Erro de Instalação", f"Falha ao instalar dependências.\nDetalhes do erro:\n{error}")

class TelaFerramentas(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        title_label = QLabel("Baixar Ferramentas de Desenvolvimento 🛠️")
        title_label.setObjectName("titleLabel")
        main_layout.addWidget(title_label)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_content_widget)
        scroll_layout.setSpacing(20)

        # 1. Editores de Código / IDEs
        self.add_tool_category(
            scroll_layout, "1. Editores de Código / IDEs",
            [
                ("Visual Studio Code (VSCode)", "Editor de código-fonte leve e poderoso.", "https://code.visualstudio.com/download"),
                ("JetBrains IDEs (PyCharm, WebStorm, etc.)", "IDEs inteligentes para várias linguagens, como Python e Web.", "https://www.jetbrains.com/products/"),
                ("Eclipse", "Plataforma de IDE extensível, popular para Java e C/C++.", "https://www.eclipse.org/downloads/"),
                ("Notepad++", "Editor de texto leve e rápido para Windows.", "https://notepad-plus-plus.org/downloads/"),
                ("Sublime Text", "Editor de texto sofisticado para código, marcação e prosa.", "https://www.sublimetext.com/3"),
                ("Vim / Neovim", "Editores de texto poderosos e configuráveis, baseados em terminal.", "https://vim.org/download.php"),
            ]
        )
        
        # 2. Gerenciadores de Pacotes
        self.add_tool_category(
            scroll_layout, "2. Gerenciadores de Pacotes",
            [
                ("Node.js/NPM/Yarn/Pnpm", "Gerenciador de pacotes para JavaScript/TypeScript.", "https://nodejs.org/en/download/"),
                ("pip / pipenv / poetry", "Gerenciador de pacotes para Python.", "https://pypi.org/project/pip/"),
                ("Composer", "Gerenciador de dependências para PHP.", "https://getcomposer.org/download/"),
                ("Cargo", "Sistema de compilação e gerenciador de pacotes do Rust.", "https://doc.rust-lang.org/cargo/getting-started/installation.html"),
                ("Homebrew", "Gerenciador de pacotes para macOS e Linux.", "https://brew.sh/"),
                ("Chocolatey", "Gerenciador de pacotes para Windows.", "https://chocolatey.org/install"),
            ]
        )

        # 3. Frameworks e Bibliotecas Populares
        self.add_tool_category(
            scroll_layout, "3. Frameworks e Bibliotecas Populares",
            [
                ("React, Angular, Vue", "Bibliotecas e frameworks para desenvolvimento Front-End.", "https://reactjs.org/docs/getting-started.html"),
                ("Next.js, Nuxt.js", "Frameworks para aplicações web full-stack.", "https://nextjs.org/docs"),
                ("Express (Node.js), Django (Python)", "Frameworks para desenvolvimento Back-End.", "https://expressjs.com/en/starter/installing.html"),
                ("Laravel (PHP), .NET Core (C#)", "Frameworks de back-end robustos.", "https://laravel.com/docs/10.x/installation"),
            ]
        )

        # 4. APIs e Integrações
        self.add_tool_category(
            scroll_layout, "4. APIs e Integrações",
            [
                ("Postman / Insomnia", "Ferramentas para testar e documentar APIs.", "https://www.postman.com/downloads/"),
                ("Swagger / OpenAPI", "Ferramenta para projetar e documentar APIs.", "https://swagger.io/tools/swagger-ui/"),
            ]
        )
        
        # 5. Depuração e Testes
        self.add_tool_category(
            scroll_layout, "5. Depuração e Testes",
            [
                ("Jest / Mocha / Vitest", "Frameworks de testes para JavaScript.", "https://jestjs.io/pt-br/docs/getting-started"),
                ("PHPUnit", "Framework de testes de unidade para PHP.", "https://phpunit.de/getting-started/phpunit-10.html"),
                ("PyTest / unittest", "Frameworks de testes para Python.", "https://docs.pytest.org/en/7.1.x/getting-started.html"),
            ]
        )

        # 6. Cloud e DevOps
        self.add_tool_category(
            scroll_layout, "6. Cloud e DevOps",
            [
                ("Docker / Docker Compose", "Plataforma de contêineres para construir, compartilhar e executar aplicações.", "https://www.docker.com/products/docker-desktop/"),
                ("Kubernetes", "Sistema de orquestração de contêineres.", "https://kubernetes.io/docs/setup/"),
                ("Terraform", "Ferramenta para Infraestrutura como Código (IaC).", "https://developer.hashicorp.com/terraform/downloads"),
            ]
        )

        # 7. Controle de Versão
        self.add_tool_category(
            scroll_layout, "7. Controle de Versão",
            [
                ("Git", "Sistema de controle de versão distribuído.", "https://git-scm.com/downloads"),
                ("Plataformas (GitHub, GitLab)", "Plataformas para hospedar e gerenciar repositórios Git.", "https://github.com/"),
            ]
        )
        
        # 8. Banco de Dados e Ferramentas de Gerenciamento
        self.add_tool_category(
            scroll_layout, "8. Banco de Dados e Ferramentas de Gerenciamento",
            [
                ("PostgreSQL", "Sistema de banco de dados relacional poderoso.", "https://www.postgresql.org/download/"),
                ("MySQL", "Sistema de gerenciamento de banco de dados relacional open-source.", "https://dev.mysql.com/downloads/"),
                ("SQLite", "Mecanismo de banco de dados SQL serverless.", "https://www.sqlite.org/download.html"),
                ("DBeaver", "Ferramenta universal de banco de dados.", "https://dbeaver.io/download/"),
            ]
        )

        scroll_layout.addStretch()
        scroll_area.setWidget(scroll_content_widget)
        main_layout.addWidget(scroll_area)
    
    def add_tool_category(self, parent_layout, title, tools):
        group_box = QGroupBox(title)
        group_box.setObjectName("toolGroupBox")
        layout = QVBoxLayout(group_box)
        layout.setSpacing(10)
        for name, desc, url in tools:
            layout.addWidget(self.create_tool_widget(name, desc, url))
        parent_layout.addWidget(group_box)
        
    def create_tool_widget(self, name, desc, url):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        info_layout = QVBoxLayout()
        name_label = QLabel(f"<b>{name}</b>")
        name_label.setObjectName("toolNameLabel")
        desc_label = QLabel(f"<small>{desc}</small>")
        desc_label.setWordWrap(True)
        desc_label.setObjectName("toolDescLabel")
        
        info_layout.addWidget(name_label)
        info_layout.addWidget(desc_label)
        layout.addLayout(info_layout)
        
        spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addItem(spacer)
        
        btn = QPushButton("Baixar")
        btn.setObjectName("downloadButton")
        btn.setFixedSize(120, 35)
        btn.clicked.connect(lambda: self.open_link(url))
        layout.addWidget(btn)
        
        return widget

    def open_link(self, url):
        QDesktopServices.openUrl(QUrl(url))
        
class TrocadorPHPApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gerenciador de Projetos e PHP")
        self.setMinimumSize(850, 650)
        self.set_ui()

    def set_ui(self):
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setSpacing(0)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        menu_frame = QFrame()
        menu_frame.setFrameShape(QFrame.Shape.NoFrame)
        menu_frame.setFixedWidth(250)
        menu_frame.setObjectName("menuFrame")
        
        menu_layout = QVBoxLayout(menu_frame)
        menu_layout.setContentsMargins(20, 20, 20, 20)
        menu_layout.setSpacing(10)

        menu_title = QLabel("🛠️  Ferramentas")
        menu_title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        menu_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        menu_title.setObjectName("menuTitle")
        menu_layout.addWidget(menu_title)

        # Seção 1: Controle de Versão
        section_git_label = QLabel("Controle de Versão")
        section_git_label.setObjectName("menuSectionLabel")
        menu_layout.addWidget(section_git_label)

        self.btn_goto_git_clone = QPushButton("🔗 Clonar Repositório")
        self.btn_goto_git_clone.setObjectName("navButton")
        self.btn_goto_git_clone.setCheckable(True)
        self.btn_goto_git_clone.setChecked(True)
        self.btn_goto_git_clone.clicked.connect(lambda: self.switch_page_with_animation(0))
        menu_layout.addWidget(self.btn_goto_git_clone)

        self.btn_goto_git_pull = QPushButton("📥 Atualizar Repositório")
        self.btn_goto_git_pull.setObjectName("navButton")
        self.btn_goto_git_pull.setCheckable(True)
        self.btn_goto_git_pull.clicked.connect(lambda: self.switch_page_with_animation(1))
        menu_layout.addWidget(self.btn_goto_git_pull)
        
        self.btn_goto_view_commits = QPushButton("📜 Visualizar Commits")
        self.btn_goto_view_commits.setObjectName("navButton")
        self.btn_goto_view_commits.setCheckable(True)
        self.btn_goto_view_commits.clicked.connect(lambda: self.switch_page_with_animation(2))
        menu_layout.addWidget(self.btn_goto_view_commits)
        
        # Separador visual
        menu_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))
        
        # Seção 2: Ambiente de Desenvolvimento
        section_env_label = QLabel("Ambiente de Desenvolvimento")
        section_env_label.setObjectName("menuSectionLabel")
        menu_layout.addWidget(section_env_label)

        self.btn_goto_php = QPushButton("⚙️ Trocar Versão PHP")
        self.btn_goto_php.setObjectName("navButton")
        self.btn_goto_php.setCheckable(True)
        self.btn_goto_php.clicked.connect(lambda: self.switch_page_with_animation(3))
        menu_layout.addWidget(self.btn_goto_php)
        
        self.btn_goto_deps = QPushButton("📦 Gerenciar Dependências")
        self.btn_goto_deps.setObjectName("navButton")
        self.btn_goto_deps.setCheckable(True)
        self.btn_goto_deps.clicked.connect(lambda: self.switch_page_with_animation(4))
        menu_layout.addWidget(self.btn_goto_deps)
        
        # Separador visual
        menu_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        # Seção 3: Ferramentas Úteis
        section_tools_label = QLabel("Ferramentas Úteis")
        section_tools_label.setObjectName("menuSectionLabel")
        menu_layout.addWidget(section_tools_label)

        self.btn_goto_ferramentas = QPushButton("📥 Baixar Ferramentas")
        self.btn_goto_ferramentas.setObjectName("navButton")
        self.btn_goto_ferramentas.setCheckable(True)
        self.btn_goto_ferramentas.clicked.connect(lambda: self.switch_page_with_animation(5))
        menu_layout.addWidget(self.btn_goto_ferramentas)
        
        menu_layout.addStretch()
        self.main_layout.addWidget(menu_frame)
        
        content_widget = QWidget()
        content_widget.setObjectName("contentWidget")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(15)

        self.tela_git_clone = TelaGitClone()
        self.tela_git_pull = TelaGitPull()
        self.tela_view_commits = TelaVisualizarCommits()
        self.tela_php = TelaPHP()
        self.tela_dependencias = TelaDependencias()
        self.tela_ferramentas = TelaFerramentas()

        self.stacked_widget = QStackedWidget()
        self.stacked_widget.addWidget(self.tela_git_clone)
        self.stacked_widget.addWidget(self.tela_git_pull)
        self.stacked_widget.addWidget(self.tela_view_commits)
        self.stacked_widget.addWidget(self.tela_php)
        self.stacked_widget.addWidget(self.tela_dependencias)
        self.stacked_widget.addWidget(self.tela_ferramentas)
        
        self.main_layout.addWidget(self.stacked_widget)
        
        self.tela_git_clone.project_cloned.connect(self.tela_dependencias.on_project_cloned)
        self.tela_git_clone.project_cloned.connect(self.tela_git_pull.project_path_input.setText)
        self.tela_git_clone.project_cloned.connect(self.tela_view_commits.project_path_input.setText)
        
        self.anim = QPropertyAnimation(self.stacked_widget, b"windowOpacity")
        self.anim.setDuration(300)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self.anim_group = [
            self.btn_goto_git_clone,
            self.btn_goto_git_pull,
            self.btn_goto_view_commits,
            self.btn_goto_php,
            self.btn_goto_deps,
            self.btn_goto_ferramentas
        ]
        self.btn_goto_git_clone.setChecked(True)

    def switch_page_with_animation(self, index):
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.start()
        for btn in self.anim_group:
            if self.anim_group.index(btn) != index:
                btn.setChecked(False)
        QTimer.singleShot(150, lambda: self.stacked_widget.setCurrentIndex(index))
        QTimer.singleShot(150, lambda: self.anim.setDirection(QPropertyAnimation.Direction.Backward))
        QTimer.singleShot(150, lambda: self.anim.start())
        
        if index == 3: # Índice da TelaPHP
            self.tela_php.refresh_php_version()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    
    # Tentativa de registrar a fonte para PDF
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        pdfmetrics.registerFont(TTFont('DejaVuSans', 'DejaVuSans.ttf'))
    except ImportError:
        print("Aviso: A biblioteca 'reportlab' não está instalada.")
    except Exception as e:
        print(f"Aviso: Não foi possível carregar a fonte 'DejaVuSans.ttf' para geração de PDF. Erro: {e}")
        print("Tente instalar a fonte ou coloque o arquivo 'DejaVuSans.ttf' no diretório do projeto.")
    
    # Estilos CSS
    app.setStyleSheet("""
        * { 
            font-family: 'Segoe UI Emoji', 'Arial'; 
            font-size: 14px; 
            color: #f0f4f8; /* Cor do texto padrão para o tema escuro */
        }
        QWidget {
            background-color: #34495e; /* Fundo padrão para toda a aplicação */
        }
        #menuFrame { 
            background-color: #2c3e50; 
            border-right: 1px solid #34495e; 
        }
        #menuSectionLabel {
            font-size: 11px;
            font-weight: bold;
            color: #bdc3c7;
            text-transform: uppercase;
            letter-spacing: 1px;
            padding: 5px 10px;
        }
        #navButton { 
            text-align: left; 
            padding: 12px 10px; 
            margin-bottom: 5px; 
            border: none; 
            background-color: #2c3e50; 
            border-left: 4px solid transparent; 
            border-radius: 5px; 
        }
        #navButton:hover { 
            background-color: #3e5264; 
        }
        #navButton:checked { 
            background-color: #3e5264; 
            border-left: 4px solid #3498db; 
        }
        #menuTitle { 
            color: #f0f4f8; 
            font-size: 18px; 
            margin-bottom: 20px; 
        }
        #contentWidget { 
            background-color: #34495e; 
        }
        #titleLabel { 
            font-size: 18px; 
            font-weight: bold; 
            margin-bottom: 10px; 
        }
        #infoLabel {
            font-size: 14px;
            font-weight: bold;
            margin-top: 5px;
            margin-bottom: 10px;
            color: #bdc3c7;
        }
        #emojiIcon { 
            font-size: 18px; 
            text-align: center; 
        }
        #logFrame { 
            background-color: #2c3e50; 
            border-radius: 8px; 
            border: 1px solid #4a637c; 
        }
        QTextEdit { 
            background-color: #3e5264; 
            color: #f0f4f8; 
            border: 1px solid #4a637c; 
            padding: 8px; 
            border-radius: 5px; 
            font-size: 16px; 
            white-space: pre-wrap; /* Para quebra de linha de texto */
            word-wrap: break-word; /* Para quebra de linha de palavras longas */
        }
        QLineEdit, QComboBox, QGroupBox, QScrollArea { 
            background-color: #3e5264; 
            color: #f0f4f8; 
            border: 1px solid #4a637c; 
            padding: 8px; 
            border-radius: 5px; 
        }
        QGroupBox { font-weight: bold; color: #f0f4f8; }
        #toolGroupBox {
            border: 1px solid #4a637c;
            border-radius: 8px;
            margin-top: 10px;
            padding: 10px;
            background-color: #2c3e50;
        }
        #toolGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 3px;
            color: #f0f4f8;
            font-weight: bold;
        }
        #toolNameLabel {
            font-size: 15px;
            font-weight: bold;
            color: #3498db;
        }
        #toolDescLabel {
            font-size: 12px;
            color: #bdc3c7;
        }
        QComboBox QAbstractItemView { 
            background-color: #3e5264; 
            color: #f0f4f8; 
            border: 1px solid #4a637c; 
            selection-background-color: #3498db; 
            padding: 5px; 
        }
        QLineEdit:focus, QComboBox:focus { 
            border: 1px solid #3498db; 
        }
        QPushButton { 
            background-color: #3498db; 
            color: white; 
            border: none; 
            padding: 10px; 
            border-radius: 5px; 
            box-shadow: 2px 2px 5px rgba(0, 0, 0, 0.2); 
            font-weight: bold; 
        }
        QPushButton:hover { 
            background-color: #2980b9; 
        }
        #downloadButton {
            background-color: #27ae60;
        }
        #downloadButton:hover {
            background-color: #229954;
        }
        QMessageBox { 
            background-color: #34495e; 
        }
        QMessageBox QLabel { 
            color: #f0f4f8; 
            font-size: 14px; 
        }
        QMessageBox QPushButton { 
            background-color: #3498db; 
            color: white; 
            padding: 8px 20px; 
        }
        QProgressBar { 
            border: 2px solid #4a637c; 
            border-radius: 5px; 
            text-align: center; 
            color: #f0f4f8; 
        }
        QProgressBar::chunk { 
            background-color: #3498db; 
            width: 10px; 
            margin: 0.5px; 
        }
    """)
    janela = TrocadorPHPApp()
    janela.show()
    sys.exit(app.exec())