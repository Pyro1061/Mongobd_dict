from os import system
import pymongo
import redis
import time

# Conexão com Redis
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Conexão do Mongo
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["cacheMongoDB"]


def procurar_mongoDB(id, usuario):
    start = time.time()
    collection = db["usuarios"]
    filtro = [
        {"$match": {"_id": int(id)}},  
        {"$lookup": {
            "from": "financeiro",
            "localField": "_id",
            "foreignField": "usuario_id",
            "as": "financeiro"
        }},
        {"$unwind": "$financeiro"},
        {"$project": {
            "_id": 0,
            "nome": 1,
            "cidade": 1,
            "inadimplente": "$financeiro.inadimplente",
            "limite_credito": "$financeiro.limite_credito"
        }},
        {"$limit": 1}
    ]

    resultado = collection.aggregate(filtro)
    dados = next(resultado, None) 
    if dados:
        if not r.exists(usuario):
            usuario_str = {k: str(v) for k, v in dados.items()}
            r.hset(usuario, mapping=usuario_str)
            r.expire(usuario, 300)
        print(dados)
        print("Tempo: ", time.time() - start)


def procurar_redis(id, usuario):    
    if not r.exists(usuario):
        return False
    else:
        start = time.time()
        husuario = r.hgetall(usuario)
        print(husuario)
        print("Tempo: ", time.time() - start)
        return True



count_hits = 0
count_misses = 0
while True:
    id_usuario = input("Informe o ID do cliente: ")
    user = f"userMongo:{id_usuario}"

    
    if procurar_redis(id_usuario, user):
        procurar_redis(id_usuario, user)
        count_hits += 1 
        print("Fonte: Redis")
    else:
        procurar_mongoDB(id_usuario, user)
        count_misses += 1
        print("Fonte: Mongo")

    continuar = input(f"Deseja continuar (n para sair): ")
    print()
    if continuar.lower() == "n": 
        break
    else: 
        continue
                
print(f"Cache Hits: {count_hits}")
print(f"Cache Misses: {count_misses}")


# db.usuarios.aggregate([
#     { $match: { _id: 2 } },
#     { $lookup: {
#         from: "financeiro", localField: "_id",
#         foreignField: "usuario_id", as: "financeiro"
#         } },
#     { $unwind: "$financeiro" },
#     { $project: {
#         _id: 0, nome: 1, cidade: 1,
#         inadimplente: "$financeiro.inadimplente",
#         limite_credito: "$financeiro.limite_credito"
#         }
#         },
#     {$limit: 1}
#     ])