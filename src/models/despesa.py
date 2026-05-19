from datetime import datetime


class Despesa:
    CATEGORIAS_VALIDAS = [
        "alimentacao",
        "transporte",
        "lazer",
        "moradia",
        "educacao",
        "saude",
        "outros"
    ]

    def __init__(self, descricao, valor, data, categoria="outros"):
        if valor <= 0:
            raise ValueError("O valor da despesa deve ser positivo")

        if categoria not in self.CATEGORIAS_VALIDAS:
            raise ValueError("Categoria inválida")

        self.descricao = descricao
        self.valor = float(valor)
        self.data = data
        self.categoria = categoria

        self.validar_data()

    def validar_data(self):
        datetime.strptime(self.data, "%Y-%m-%d")

    def to_dict(self):
        return {
            "descricao": self.descricao,
            "valor": self.valor,
            "data": self.data,
            "categoria": self.categoria
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            descricao=data["descricao"],
            valor=data["valor"],
            data=data["data"],
            categoria=data["categoria"]
        )
