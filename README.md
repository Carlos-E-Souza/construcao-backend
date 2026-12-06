# construcao-backend
Repositorio para o desenvolvimento do projeto da disciplina de Construção de Backend. O projeto tem como objetivo desenvolver uma aplicação em python utilizando Django.

## Site da Padaria

Site onde o cliente compra produtos da padaria e escolhe:
- **Retirar na padaria:** escolhe um horário e recebe uma senha. Assim não forma fila.
- **Receber em casa:** informa o endereço de entrega.

A padaria gerencia produtos e pedidos pelo painel do Django Admin.

## Como rodar

```bash
# 1. Criar e ativar o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Instalar as dependências
pip install -r requirements.txt

# 3. Criar o banco de dados
python manage.py migrate

# 4. Carregar produtos de exemplo
python manage.py loaddata produtos_exemplo

# 5. Criar o usuário da padaria (para o painel)
python manage.py createsuperuser

# 6. Rodar o servidor
python manage.py runserver
```

Abra http://127.0.0.1:8000/ para ver o site.

## Painel da padaria

Acesse http://127.0.0.1:8000/admin/ com o superusuário para:
- cadastrar, editar e esconder produtos;
- ver os pedidos e mudar o status (Recebido, Em preparo, Pronto, Entregue, Cancelado).

## Testes

```bash
python manage.py test
```
