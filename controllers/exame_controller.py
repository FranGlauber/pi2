@app.route("/exame/create", methods=["POST"])
@cargo_required("administrador", "analista")
def criar_exame():
    with Session() as db:
        exame = Exames(
            nome=request.form.get("nome", "").strip(),
            descricao=request.form.get("descricao", "").strip(),
            material=request.form.get("material"),
            prazo=request.form.get("prazo", type=int),
            prazo_unidade=request.form.get("prazoUnidade"),
            status=request.form.get("statusExame"),
            nome_paciente=request.form.get("nomePaciente", "").strip(),
        )
        db.add(exame)
        db.commit()

    flash("Exame cadastrado com sucesso.")
    return redirect(url_for("registrar_exames"))