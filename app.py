from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'castanhal_seguro_2026' 
SENHA_ADMIN = "admin123"

# --- CONFIGURAÇÃO DA BASE DE DADOS ---

def conectar_banco():
    conexao = sqlite3.connect('banco.db')
    conexao.row_factory = sqlite3.Row 
    return conexao

def criar_tabelas():
    conexao = conectar_banco()
    cursor = conexao.cursor()
    # Pontos de Coleta
    cursor.execute('''CREATE TABLE IF NOT EXISTS pontos_coleta (id INTEGER PRIMARY KEY AUTOINCREMENT, nome_local TEXT NOT NULL, cep TEXT NOT NULL, endereco TEXT NOT NULL, categorias TEXT NOT NULL, contacto TEXT NOT NULL)''')
    # Avaliações
    cursor.execute('''CREATE TABLE IF NOT EXISTS avaliacoes (id INTEGER PRIMARY KEY AUTOINCREMENT, ponto_coleta_id INTEGER NOT NULL, nome_avaliador TEXT NOT NULL, nota INTEGER NOT NULL, comentario TEXT, data_avaliacao DATETIME DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(ponto_coleta_id) REFERENCES pontos_coleta(id))''')
    # Campanhas
    cursor.execute('''CREATE TABLE IF NOT EXISTS campanhas (id INTEGER PRIMARY KEY AUTOINCREMENT, titulo TEXT NOT NULL, descricao TEXT NOT NULL, ong_parceira TEXT NOT NULL, status TEXT DEFAULT 'Ativa')''')
    # Galeria
    cursor.execute('''CREATE TABLE IF NOT EXISTS galeria (id INTEGER PRIMARY KEY AUTOINCREMENT, url_imagem TEXT NOT NULL, legenda TEXT NOT NULL)''')
    
    conexao.commit()
    conexao.close()

# --- ROTAS PÚBLICAS ---

@app.route('/')
def home():
    conexao = conectar_banco()
    cursor = conexao.cursor()
    
    # Busca Locais com Ranking (Média de notas)
    cursor.execute('''
        SELECT p.*, IFNULL(AVG(a.nota), 0) as media_notas 
        FROM pontos_coleta p 
        LEFT JOIN avaliacoes a ON p.id = a.ponto_coleta_id 
        GROUP BY p.id 
        ORDER BY media_notas DESC
    ''')
    locais = cursor.fetchall()

    # Busca Campanhas Ativas
    cursor.execute("SELECT * FROM campanhas WHERE status = 'Ativa'")
    campanhas = cursor.fetchall()

    # Busca Fotos da Galeria
    cursor.execute("SELECT * FROM galeria ORDER BY id DESC")
    fotos_galeria = cursor.fetchall()

    conexao.close()
    return render_template('index.html', locais=locais, campanhas=campanhas, fotos_galeria=fotos_galeria)

@app.route('/detalhes/<int:id>')
def detalhes(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute('SELECT * FROM pontos_coleta WHERE id = ?', (id,))
    local = cursor.fetchone()
    cursor.execute('SELECT * FROM avaliacoes WHERE ponto_coleta_id = ? ORDER BY data_avaliacao DESC', (id,))
    avaliacoes = cursor.fetchall()
    conexao.close()
    return render_template('detalhes.html', local=local, avaliacoes=avaliacoes)

@app.route('/avaliar/<int:id>', methods=['POST'])
def avaliar(id):
    nome = request.form.get('nome_avaliador', 'Anônimo')
    nota = int(request.form['nota'])
    comentario = request.form['comentario']

    # Proteção contra manipulação de notas no HTML
    if nota < 1 or nota > 5:
        flash('Tentativa de fraude detetada: A nota deve ser entre 1 e 5.', 'erro')
        return redirect(url_for('detalhes', id=id))

    # --- AJUSTE DE FUSO HORÁRIO (UTC-3) ---
    from datetime import datetime, timedelta
    horario_local = datetime.utcnow() - timedelta(hours=3)
    data_formatada = horario_local.strftime('%Y-%m-%d %H:%M:%S')

    conexao = conectar_banco()
    cursor = conexao.cursor()
    
    # Injetamos a data_formatada diretamente no banco de dados
    cursor.execute('''
        INSERT INTO avaliacoes (ponto_coleta_id, nome_avaliador, nota, comentario, data_avaliacao) 
        VALUES (?, ?, ?, ?, ?)
    ''', (id, nome, nota, comentario, data_formatada))
    
    conexao.commit()
    conexao.close()
    
    flash('Avaliação enviada com sucesso!', 'sucesso')
    return redirect(url_for('detalhes', id=id))

# --- AUTENTICAÇÃO E ÁREA ADMIN ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['senha'] == SENHA_ADMIN:
            session['logado'] = True 
            return redirect(url_for('home'))
        flash('Senha incorreta!', 'erro')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logado', None)
    return redirect(url_for('home'))

@app.route('/cadastrar', methods=['GET', 'POST'])
def cadastrar():
    if not session.get('logado'):
        return redirect(url_for('login'))

    if request.method == 'POST':
        nome = request.form['nome'].strip()
        cep = request.form['cep']
        rua = request.form['rua']
        numero = request.form['numero']
        contacto = request.form['contacto']
        
        # BLINDAGEM DE DADOS
        if len(nome) > 100:
            flash('O nome da instituição é demasiado longo (máximo 100 carateres).', 'perigo')
            return redirect(request.url)
            
        cep_limpo = ''.join(filter(str.isdigit, cep))
        if len(cep_limpo) != 8:
            flash('CEP inválido! Certifica-te de que introduzes os 8 números corretamente.', 'perigo')
            return redirect(request.url)
        cep = cep_limpo 

        if len(contacto) < 14:
            flash('Por favor, digita um número de contacto válido e completo.', 'perigo')
            return redirect(request.url)

        lista_categorias = request.form.getlist('categorias')
        if not lista_categorias: 
            flash('Por favor, seleciona pelo menos uma categoria do que o local aceita.', 'perigo')
            return redirect(request.url)
        
        categorias_string = ", ".join(lista_categorias)
        endereco_completo = f"{rua}, Nº {numero}" if numero else rua

        conexao = conectar_banco()
        cursor = conexao.cursor()
        
        # Prevenção de duplicação
        cursor.execute('SELECT id FROM pontos_coleta WHERE nome_local = ?', (nome,))
        ong_existente = cursor.fetchone()
        
        if ong_existente:
            conexao.close()
            flash('Esta instituição já está registada no sistema!', 'perigo')
            return redirect(request.url)
            
        cursor.execute('''
            INSERT INTO pontos_coleta (nome_local, cep, endereco, categorias, contacto)
            VALUES (?, ?, ?, ?, ?)
        ''', (nome, cep, endereco_completo, categorias_string, contacto))
        
        conexao.commit()
        conexao.close()
        
        flash('Instituição registada com sucesso!', 'sucesso')
        return redirect(url_for('home'))

    return render_template('cadastro.html')

@app.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar(id):
    if not session.get('logado'):
        return redirect(url_for('login'))
        
    conexao = conectar_banco()
    cursor = conexao.cursor()
    
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        cep = request.form['cep']
        rua = request.form['rua']
        numero = request.form.get('numero', '').strip()
        contacto = request.form['contacto']
        
        # BLINDAGEM DE DADOS
        if len(nome) > 100:
            flash('O nome da instituição é demasiado longo (máximo 100 carateres).', 'perigo')
            return redirect(request.url)
            
        cep_limpo = ''.join(filter(str.isdigit, cep))
        if len(cep_limpo) != 8:
            flash('CEP inválido! Certifica-te de que introduzes os 8 números corretamente.', 'perigo')
            return redirect(request.url)
        cep = cep_limpo 

        if len(contacto) < 14:
            flash('Por favor, digita um número de contacto válido e completo.', 'perigo')
            return redirect(request.url)

        lista_categorias = request.form.getlist('categorias')
        if not lista_categorias:
            flash('Por favor, seleciona pelo menos uma categoria do que o local aceita.', 'perigo')
            return redirect(request.url)

        categorias_string = ", ".join(lista_categorias)
        endereco_completo = f"{rua}, Nº {numero}" if numero else rua

        cursor.execute('''
            UPDATE pontos_coleta 
            SET nome_local=?, cep=?, endereco=?, categorias=?, contacto=? 
            WHERE id=?
        ''', (nome, cep, endereco_completo, categorias_string, contacto, id))
        
        conexao.commit()
        conexao.close()
        
        flash('Dados atualizados com sucesso!', 'sucesso')
        return redirect(url_for('home'))
        
    cursor.execute('SELECT * FROM pontos_coleta WHERE id = ?', (id,))
    local = cursor.fetchone()
    conexao.close()
    
    return render_template('editar.html', local=local)

# --- SISTEMA DE EXCLUSÃO ---

@app.route('/confirmar_exclusao/<int:id>')
def confirmar_exclusao(id):
    if not session.get('logado'):
        return redirect(url_for('login'))
    
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute('SELECT * FROM pontos_coleta WHERE id = ?', (id,))
    local = cursor.fetchone()
    conexao.close()
    return render_template('confirmar_exclusao.html', local=local)

@app.route('/deletar/<int:id>', methods=['POST'])
def deletar(id):
    if not session.get('logado'): 
        return redirect(url_for('login'))
    
    if request.form['senha'] != SENHA_ADMIN:
        flash('Senha incorreta! Exclusão cancelada.', 'erro')
        return redirect(url_for('home'))

    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute('DELETE FROM avaliacoes WHERE ponto_coleta_id = ?', (id,))
    cursor.execute('DELETE FROM pontos_coleta WHERE id = ?', (id,))
    conexao.commit()
    conexao.close()
    
    flash('Instituição removida com segurança!', 'sucesso')
    return redirect(url_for('home'))

# --- GERENCIAMENTO DE CAMPANHAS E GALERIA ---

@app.route('/gerenciar_campanhas', methods=['GET', 'POST'])
def gerenciar_campanhas():
    if not session.get('logado'): return redirect(url_for('login'))
    conexao = conectar_banco()
    cursor = conexao.cursor()
    
    if request.method == 'POST':
        cursor.execute('INSERT INTO campanhas (titulo, descricao, ong_parceira) VALUES (?, ?, ?)', 
                       (request.form['titulo'], request.form['descricao'], request.form['ong_parceira']))
        conexao.commit()
        flash('Campanha lançada!', 'sucesso')
        
    cursor.execute('SELECT * FROM campanhas ORDER BY id DESC')
    campanhas = cursor.fetchall()
    conexao.close()
    return render_template('gerenciar_campanhas.html', campanhas=campanhas)

@app.route('/alternar_campanha/<int:id>')
def alternar_campanha(id):
    if not session.get('logado'): return redirect(url_for('login'))
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute('SELECT status FROM campanhas WHERE id = ?', (id,))
    novo_status = 'Inativa' if cursor.fetchone()['status'] == 'Ativa' else 'Ativa'
    cursor.execute('UPDATE campanhas SET status = ? WHERE id = ?', (novo_status, id))
    conexao.commit()
    conexao.close()
    return redirect(url_for('gerenciar_campanhas'))

@app.route('/gerenciar_galeria', methods=['GET', 'POST'])
def gerenciar_galeria():
    if not session.get('logado'): return redirect(url_for('login'))
    
    conexao = conectar_banco()
    cursor = conexao.cursor()
    
    if request.method == 'POST':
        url_imagem = request.form['url_imagem'].strip()
        legenda = request.form['legenda'].strip()
        
        # Trava 1: Extensão válida
        if not url_imagem.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif')):
            flash('O caminho da imagem deve terminar com .jpg, .png, .jpeg, .webp ou .gif', 'perigo')
            return redirect(request.url)
            
        # Trava 2: Estrutura do link real
        if not url_imagem.startswith(('http://', 'https://', '/static/')):
            flash('Link inválido! Usa um link da internet (http://...) ou um caminho do sistema (/static/...)', 'perigo')
            return redirect(request.url)
            
        cursor.execute('INSERT INTO galeria (url_imagem, legenda) VALUES (?, ?)', (url_imagem, legenda))
        conexao.commit()
        flash('Foto adicionada com sucesso à galeria!', 'sucesso')
        
    cursor.execute('SELECT * FROM galeria ORDER BY id DESC')
    fotos = cursor.fetchall()
    conexao.close()
    return render_template('gerenciar_galeria.html', fotos=fotos)

@app.route('/excluir_foto/<int:id>')
def excluir_foto(id):
    if not session.get('logado'): return redirect(url_for('login'))
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute('DELETE FROM galeria WHERE id = ?', (id,))
    conexao.commit()
    conexao.close()
    flash('Foto removida da galeria.', 'sucesso')
    return redirect(url_for('gerenciar_galeria'))

if __name__ == '__main__':
    criar_tabelas()
    app.run(debug=True)