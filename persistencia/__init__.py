"""Camada de Gerência de Dados (CGD): padrão DAO sobre o SQLAlchemy.

As classes DAO guardam e recuperam objetos de domínio. Só as classes de
aplicação (CGT) chamam os DAOs, e são elas que confirmam as transações.

Módulos: db (mapeamento), transacao, dao_base, item_estoque_dao
(ItemEstoqueDAO, MaterialDAO, ProdutoDAO), movimentacao_dao e usuario_dao.
Os DAOs não são importados aqui porque as classes de domínio dependem de
persistencia.db para o mapeamento objeto-relacional.
"""
