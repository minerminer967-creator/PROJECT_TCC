from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from models import OrdemServico
from classificador import classificar, gerar_resumo

ia_bp = Blueprint('ia', __name__)


@ia_bp.route('/classificar', methods=['POST'])
@jwt_required()
def classificar_texto():
    """Classifica um texto livre. Body: {"texto": "..."}"""
    data = request.get_json(silent=True) or {}
    texto = (data.get('texto') or '').strip()
    if not texto:
        return jsonify({"erro": "texto é obrigatório"}), 400
    return jsonify(classificar(texto)), 200


@ia_bp.route('/os/<int:id>', methods=['GET'])
@jwt_required()
def classificar_os(id):
    """Classifica uma ordem de serviço já cadastrada."""
    ordem = OrdemServico.query.get_or_404(id)
    resultado = classificar(f"{ordem.problema_relatado or ''} {ordem.diagnostico or ''}")
    resultado["os_id"] = ordem.id
    return jsonify(resultado), 200


@ia_bp.route('/resumo', methods=['GET'])
@jwt_required()
def resumo():
    """Resumo das OS dos últimos N dias. Ex: /api/ia/resumo?dias=30"""
    try:
        dias = int(request.args.get('dias', 30))
    except ValueError:
        return jsonify({"erro": "dias deve ser um número"}), 400
    if dias < 1 or dias > 365:
        return jsonify({"erro": "dias deve estar entre 1 e 365"}), 400

    limite = datetime.utcnow() - timedelta(days=dias)
    ordens = OrdemServico.query.filter(OrdemServico.criado_em >= limite).all()
    lista = [
        {"problema": o.problema_relatado, "diagnostico": o.diagnostico, "status": o.status}
        for o in ordens
    ]
    return jsonify(gerar_resumo(lista, dias)), 200
