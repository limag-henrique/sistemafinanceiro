from datetime import datetime


class Receita:
    def __init__(self, descricao, valor, data, categoria="geral"):
        if valor <= 0:
            raise ValueError("O valor da receita deve ser positivo")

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
            categoria=data.get("categoria", "geral")
        )
