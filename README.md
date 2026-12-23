# Corte Rápido Barbearia

Sistema de agendamento para barbearia, feito em Python + Flask com PostgreSQL. O
cliente se cadastra, marca e cancela horários pelo site e recebe avisos por e-mail.
O administrador controla a agenda, os profissionais, os serviços e os dados da
barbearia. Projeto de estudo da residência de back-end.

## Estrutura

```
barbearia/
├── app.py               # rotas Flask: recebem os formulários e montam as páginas
├── db.py                # conexão, criação das tabelas e consultas SQL
├── agenda.py            # regra de negócio: horário de funcionamento e horários livres
├── config_exemplo.py    # modelo do config.py, que guarda as senhas e não vai para o Git
├── emails.py            # monta e envia os e-mails
├── codigos.py           # código de 6 números do cadastro e da troca de senha
├── lembretes.py         # envia o lembrete 2 horas antes do horário
├── requirements.txt
├── templates/           # páginas HTML geradas pelo Flask (Jinja2)
│   ├── base.html
│   ├── topo.html        # barra do topo, usada nas páginas internas
│   ├── avisos.html      # mensagens de sucesso e erro
│   ├── login.html
│   ├── cadastro.html
│   ├── confirmar_email.html
│   ├── esqueci_senha.html
│   ├── nova_senha.html
│   ├── aviso_email.html # aviso de e-mail não configurado
│   ├── editar_servico.html
│   ├── editar_barbearia.html
│   ├── dias_horarios.html # dias e horários, usado em duas telas
│   ├── editar_profissional.html
│   ├── abas.html        # abas do topo
│   ├── informacoes.html # informações da barbearia na página inicial
│   ├── administracao.html # profissionais e serviços (só admin)
│   ├── home.html        # serviços e agenda
│   └── agendar.html     # dia, profissional e horário de um serviço
└── static/
    └── style.css
```

Não há JavaScript: todas as páginas são montadas pelo Flask em Python, e
cada escolha (filtro, dia, profissional, horário) é um link ou um formulário.

## Como rodar

1. Instale o PostgreSQL.
2. Copie `config_exemplo.py` com o nome `config.py`. Em `BANCO_SENHA`, coloque a senha
   do seu PostgreSQL, e troque a `CHAVE_SECRETA` por um texto aleatório.
3. Instale as dependências:
   ```
   pip install -r requirements.txt
   ```
4. Rode o servidor. Na primeira vez ele cria sozinho o banco `salao`, as
   tabelas, os serviços e profissionais de exemplo e o admin padrão:
   ```
   python app.py
   ```
5. Acesse http://127.0.0.1:5000

## Como configurar o e-mail

Enquanto o e-mail estiver vazio em `config.py`, nenhum e-mail é enviado: as mensagens (e os
códigos) aparecem no terminal. Para enviar de verdade pelo Gmail:

1. Ative a verificação em duas etapas na conta do Google.
2. Crie uma senha de app em https://myaccount.google.com/apppasswords
3. Preencha `EMAIL_REMETENTE` e `EMAIL_SENHA_DE_APP` em `config.py`.

Não publique o `config.py`: ele tem as suas senhas.

## Tabelas

| Tabela          | Campos principais                                                    |
|-----------------|----------------------------------------------------------------------|
| `usuarios`      | id, nome, email, senha_hash, perfil (`cliente` / `admin`)            |
| `servicos`      | id, area, nome, descricao, duracao_minutos, preco, ativo             |
| `profissionais` | id, nome, ativo                                                      |
| `agendamentos`  | id, cliente_id, profissional_id, servico_id, inicio, fim, status, lembrete_enviado |
| `estabelecimento` | nome, descricao, endereco, telefone, pagamentos, comodidades        |
| `funcionamento` | dia_semana, aberto, hora_abre, hora_fecha                            |
| `disponibilidades` | profissional_id, dia_semana, trabalha, hora_inicio, hora_fim       |
| `bloqueios`     | id, profissional_id (vazio = todos), inicio, fim, motivo             |
| `codigos`       | email, tipo, codigo_hash, enviado_em, valido_ate, tentativas         |

## Rotas

| Método | Rota                | Descrição                                        |
|--------|---------------------|--------------------------------------------------|
| GET, POST | `/login`         | Tela e envio do login                            |
| GET, POST | `/cadastro`      | Tela e envio do cadastro                         |
| GET    | `/home`             | Serviços (`?area=`) ou agenda (`?aba=agenda`, admin filtra com `&profissional_id=`) |
| GET, POST | `/agendar/<id>`  | Escolha do dia, profissional e horário (`?data=&profissional_id=`) e confirmação |
| GET    | `/logout`           | Encerra a sessão                                 |
| POST   | `/agendamentos/<id>/status` | Admin confirma, conclui ou cancela            |
| POST   | `/agendamentos/<id>/cancelar` | Cliente cancela até 2 horas antes          |
| GET, POST | `/confirmar-email` | Código enviado no cadastro                    |
| POST   | `/reenviar-codigo`  | Envia outro código do cadastro                   |
| GET, POST | `/esqueci-senha`, `/nova-senha` | Troca de senha com código por e-mail |
| POST   | `/administracao/bloqueios`, `/administracao/bloqueios/<id>/remover` | Admin bloqueia e libera horários |
| GET, POST | `/administracao/profissionais/<id>/editar`, `/administracao/servicos/<id>/editar` | Admin edita |
| GET    | `/administracao`    | Admin vê profissionais e serviços                |
| GET, POST | `/administracao/barbearia` | Admin edita os dados e o horário da barbearia |
| POST   | `/administracao/profissionais`, `/administracao/servicos` | Admin adiciona |
| POST   | `/administracao/profissionais/<id>/remover`, `/administracao/servicos/<id>/ativo` | Admin remove (serviço também reativa) |

Os erros e avisos voltam junto com a página, em vermelho ou verde.

## Como os horários livres são calculados

Em `agenda.py`: a barbearia começa abrindo de segunda a sexta das 9h às 20h e sábado
das 9h às 18h, e o admin muda isso em Administração. Os horários começam a cada
30 minutos. Para cada horário, o sistema verifica se o serviço inteiro (pela
sua duração) cabe antes do fechamento e se não encavala com outro agendamento
do mesmo profissional. Horários bloqueados e que já passaram não aparecem.

Cada profissional pode ter dias de folga e horário próprio (tela de Editar). Sem
isso, vale o horário da barbearia.

## Status dos agendamentos

- `pendente`: o cliente marcou. O admin pode confirmar ou cancelar.
- `confirmado`: o admin pode concluir ou cancelar.
- `concluido`: quando o horário passa, o sistema conclui sozinho. Se o cliente
  faltou, o admin clica em "Não veio" e o agendamento vira cancelado.
- `cancelado`: o horário volta a ficar livre. O cliente também pode cancelar pelo
  site, até 2 horas antes.

## E-mails enviados

- Código para confirmar o cadastro e para trocar a senha (vale 15 minutos e
  aceita 5 tentativas).
- Confirmação logo depois de agendar.
- Lembrete 2 horas antes. Só é enviado enquanto o programa está ligado.

## Acesso de administrador

O sistema cria automaticamente um admin padrão (caso ainda não exista) com
login `admin` e senha `admin`. Quem se cadastra pela tela vira sempre
`cliente`. Admin e cliente abrem a mesma página inicial; o admin vê a agenda
da barbearia inteira ou de cada profissional, e o cliente só os próprios horários.

## Observações de estudo

- A senha nunca é salva pura: usei `generate_password_hash` /
  `check_password_hash` do Werkzeug (vem junto com o Flask).
- As consultas usam parâmetros `%s` do psycopg2, o que evita SQL Injection.
- Informar separadamente "e-mail incorreto" e "senha incorreta" ajuda
  o usuário, mas em sistemas reais costuma-se usar uma mensagem única
  ("e-mail ou senha incorretos") para não revelar quais e-mails existem.
