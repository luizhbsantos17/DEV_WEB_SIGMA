from persistencia.db import db


class DAOBase:
    """Operações comuns de armazenamento e recuperação de objetos de domínio.

    As classes DAO não confirmam transações: quem confirma ou desfaz é a
    classe de aplicação do CGT (RNF06), por meio de persistencia.transacao.
    """

    modelo = None

    @classmethod
    def obter_por_id(cls, objeto_id):
        return db.session.get(cls.modelo, objeto_id)

    @classmethod
    def salvar(cls, objeto):
        db.session.add(objeto)
        db.session.flush()
        return objeto

    @classmethod
    def excluir(cls, objeto):
        db.session.delete(objeto)

    @classmethod
    def listar_todos(cls):
        return cls.modelo.query.all()
