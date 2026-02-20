import redis
import psycopg2
import json
from os import system

# Conexão com Redis
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Conectar ao PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    database="db_MacDonatos",
    user="postgres",
    password="1234"
)
conn.autocommit = True
cursor = conn.cursor()
fila = "pedidos:fila"

def novo_pedido():
    # Listar usuarios
    cursor.execute("SELECT * FROM users;")
    users = cursor.fetchall()
    print("\n-- Usuários --")
    for i in users:
        print(f"{i[0]} | {i[1]} | {i[2]}")
    id_usuario = int(input("\nInforme o id_usuario: "))

    if id_usuario not in [i[0] for i in users]:
        print("ERRO: ID do usuário não encontrado.")
        input("")
        system("cls")
        return

    # Listar Produtos 
    cursor.execute("SELECT * FROM products;")
    products = cursor.fetchall()
    
    pedido = {}
    continuar = "s"
    total = 0
    
    while continuar.lower() != "n":
        print("\n-- Produtos --")
        for i in products:
            print(f"{i[0]} | {i[1]} | {i[2]} | R$ {i[3]}")
        id_produto = int(input("\nInforme o id_produto: "))
        
        if id_produto not in [i[0] for i in products]:
            print("ERRO: ID do produto não encontrado.")
            continue
        
        quantidade = int(input("Quantidade: "))
        
        for p in products:
            if p[0] == id_produto:
                preco = p[3]
                pedido[str(id_produto)] = {
                    "produto": p[1],
                    "quantidade": int(quantidade),
                    "preco": float(preco)
                }
                total += quantidade * preco
        
        continuar = input("Deseja adicionar mais produtos? (s/n): ")

    if not pedido:
        print("Nenhum produto adicionado.")
        return

    # Inserir no SQL e retornar order_id
    cursor.execute(f"INSERT INTO orders (user_id) VALUES ({id_usuario});")

    cursor.execute("SELECT MAX(id) FROM orders;")
    order_id = cursor.fetchone()[0]

    for pid, item in pedido.items():
        cursor.execute(
            f"INSERT INTO order_items (order_id, product_id, quantity, total_price) VALUES ({order_id}, {pid}, {item["quantidade"]}, {item["quantidade"] * item["preco"]});"
        )

    # Inserir no Redis
    pedido_json = json.dumps({
        "order_id": order_id,
        "user_id": id_usuario,
        "itens": pedido,
        "total": float(total)
    })
    r.rpush(fila, pedido_json)

    print(f"\nPedido #{order_id} criado no SQL e enfileirado no Redis.")


def proximo_pedido():
    pedido_json = r.lindex(fila, 0)
    if not pedido_json:
        print("Fila vazia!")
        return
    pedido = json.loads(pedido_json)

    cursor.execute(f"SELECT name FROM users WHERE id={pedido["user_id"]};")
    cliente = cursor.fetchone()[0]

    #
    print(f"\nPróximo pedido: {pedido['order_id']} - Cliente: {cliente}")
    for pid, item in pedido["itens"].items():
        print(f" - {item['produto']} x{item['quantidade']} (R$ {item['quantidade']*item['preco']:.2f})")
    print(f"Total: R$ {pedido['total']:.2f}")


    finalizar = input("Finalizar pedido? (s/n): ")
    if finalizar.lower() == "s":
        cursor.execute(f"UPDATE orders SET status='CONCLUIDO' WHERE id={pedido["order_id"]};")
        r.lpop(fila)
        print(f"Pedido #{pedido["order_id"]} finalizado e removido da fila.")


def pedidos_fila():
    pedidos = r.lrange(fila, 0, -1)
    if not pedidos:
        print("Fila vazia!")
        return

    print("\n-- Fila Atual --")
    for p in pedidos:
        pedido = json.loads(p)
        print(f"Pedido {pedido['order_id']} - Total: R$ {pedido['total']:.2f}")


def quant_pedido():
    print(f"Quantidade na fila: {r.llen(fila)}")


def list_pedidos():
    cursor.execute("""
        SELECT o.id, u.name, o.status, o.created_at
        FROM orders o
        JOIN users u ON u.id = o.user_id
        ORDER BY o.id;
    """)
    pedidos = cursor.fetchall()
    for pedido in pedidos:
        print(pedido)


while True:    
    system("cls")
    print("""\n=== MENU DO MAC-DONATOS 🍟 ===
1 - Inserir novo pedido 
2 - Mostrar o próximo pedido 
3 - Exibir fila 
4 - Quantidade na fila
5 - Listar todos os pedidos SQL
0 - Sair
""")
    op = int(input("> ")) 
    if op == 1:
        novo_pedido()
        
    elif op == 2:
        proximo_pedido()
        
    elif op == 3:
        pedidos_fila()
        
    elif op == 4:
        quant_pedido()
        
    elif op == 5:
        list_pedidos()
        
    elif op == 0:
        print("Saindo...")
        break
    
    else:
        print("Opção inválida!")

    input("")
