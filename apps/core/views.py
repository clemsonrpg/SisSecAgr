from django.shortcuts import render
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Count, Q, Prefetch
from django.db.models.functions import TruncMonth
import json
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from django.contrib.auth.decorators import login_required

from apps.servicos.models import Servico
from apps.pessoas.models import Pessoa, Propriedade

@login_required
def index(request):
    hoje = timezone.localdate()


    aniversariantes_queryset = Pessoa.objects.filter(
        data_nascimento__month=hoje.month,
        data_nascimento__day=hoje.day
    ).prefetch_related(
        Prefetch(
            'servicos',
            queryset=Servico.objects.order_by('-data_servico', '-id'),
            to_attr='ultimos_servicos'
        )
    )

    lista_aniversariantes = []
    for p in aniversariantes_queryset:
        idade = hoje.year - p.data_nascimento.year - (
            (hoje.month, hoje.day) < (p.data_nascimento.month, p.data_nascimento.day)
        )
        
        ultimo_servico = p.ultimos_servicos[0].nome_servico if p.ultimos_servicos else "Nenhum serviço"

        lista_aniversariantes.append({
            "nome": p.nome,
            "email": p.email or "Não informado",
            "telefone": p.telefone or "Não informado",
            "idade": idade,
            "servico": ultimo_servico
        })

    context = {
        'total_pessoas': Pessoa.objects.count(),
        'total_servicos': Servico.objects.count(),
        'lista_aniversariantes': lista_aniversariantes,
    }
    return render(request, 'index.html', context)

@login_required
def relatorios(request):
    template_name = 'core/relatorios.html'
    hoje = timezone.localdate()
    
    
    localidade_filtro = request.GET.get('localidade')
    servico_tipo_filtro = request.GET.get('servico_tipo')
    
    
    servicos_qs = Servico.objects.all()
    
    
    if localidade_filtro:
        servicos_qs = servicos_qs.filter(propriedade__localidade=localidade_filtro)
        dict_choices = dict(Propriedade._meta.get_field('localidade').choices)
        localidade_nome_exibicao = dict_choices.get(localidade_filtro)
    else:
        localidade_nome_exibicao = "Geral"

    if servico_tipo_filtro:
        servicos_qs = servicos_qs.filter(nome_servico=servico_tipo_filtro)


    servicos_realizados_lista = servicos_qs.select_related('propriedade__pessoa', 'propriedade').order_by('-data_servico')
    
    servicos_pendentes = servicos_qs.filter(status="Pendente")


    total_mes = servicos_qs.exclude(status="Pendente").filter(
        data_servico__month=hoje.month, 
        data_servico__year=hoje.year
    ).count()
    
    total_pendentes = servicos_pendentes.count()
    total_servicos_filtrados = servicos_qs.count()


    ranking_servicos = (
        servicos_qs.values("nome_servico")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )


    tipos_servicos_disponiveis = Servico.objects.values_list('nome_servico', flat=True).distinct().order_by('nome_servico')


    ultimos_6_meses = (
        servicos_qs.exclude(status="Pendente")
        .annotate(mes=TruncMonth('data_servico'))
        .values('mes')
        .annotate(total=Count('id'))
        .order_by('-mes')[:6]
    )
    
    dados_grafico = {
        "labels": [item['mes'].strftime("%m/%Y") for item in reversed(ultimos_6_meses)],
        "valores": [item['total'] for item in reversed(ultimos_6_meses)]
    }

    dict_choices_all = dict(Propriedade._meta.get_field('localidade').choices)
    dados_brutos = servicos_qs.values('propriedade__localidade').annotate(total=Count('id'))
    distribuicao_regiao = [
        {
            'label': dict_choices_all.get(item['propriedade__localidade'], "Não Informado"), 
            'total': item['total']
        } for item in dados_brutos
    ]

    context = {
        "total_mes": total_mes,
        "total_pendentes": total_pendentes,
        "total_servicos_filtrados": total_servicos_filtrados,
        "ranking_servicos": ranking_servicos,
        "tipos_servicos_disponiveis": tipos_servicos_disponiveis,
        "servicos_realizados_lista": servicos_realizados_lista,
        "servicos_pendentes": servicos_pendentes,
        "grafico_dados": json.dumps(dados_grafico),
        "distribuicao_json": json.dumps(distribuicao_regiao),
        "lista_localidades_choices": Propriedade._meta.get_field('localidade').choices,
        "localidade_nome_exibicao": localidade_nome_exibicao,
        "titulo_painel": f"Evolução: {localidade_nome_exibicao}",
        "subtitulo_lista": f"Pendências: {localidade_nome_exibicao}",
    }
    return render(request, template_name, context)

@login_required
def relatorio_excel(request):
    hoje = timezone.localdate()

    localidade = request.GET.get('localidade')
    servico_tipo = request.GET.get('servico_tipo')

    servicos = Servico.objects.select_related(
        'propriedade__pessoa', 'propriedade'
    ).all()

    if localidade:
        servicos = servicos.filter(propriedade__localidade=localidade)

    if servico_tipo:
        servicos = servicos.filter(nome_servico=servico_tipo)

    total_servicos = servicos.count()
    total_pendentes = servicos.filter(status="Pendente").count()
    total_concluidos = servicos.exclude(status="Pendente").count()

    ranking_servicos = (
        servicos.values("nome_servico")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="relatorio_servicos_{hoje.strftime("%d-%m-%Y")}.xlsx"'

    wb = Workbook()
    ws = wb.active
    ws.title = "Relatório de Serviços"

    ws.merge_cells("A1:G1")
    ws["A1"] = "RELATÓRIO GERAL DE SERVIÇOS"
    ws["A1"].font = Font(size=14, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center")

    ws.merge_cells("A2:G2")
    ws["A2"] = f"Emitido em: {hoje.strftime('%d/%m/%Y')}"
    ws["A2"].alignment = Alignment(horizontal="center")

    ws["A4"] = "Localidade:"
    ws["B4"] = localidade if localidade else "Todas"

    ws["A5"] = "Tipo de Serviço:"
    ws["B5"] = servico_tipo if servico_tipo else "Todos"

    ws["D4"] = "Total Serviços:"
    ws["E4"] = total_servicos

    ws["D5"] = "Concluídos:"
    ws["E5"] = total_concluidos

    ws["D6"] = "Pendentes:"
    ws["E6"] = total_pendentes

    ws["D8"] = "RANKING DOS SERVIÇOS MAIS SOLICITADOS"
    ws["D8"].font = Font(bold=True)

    ws["D9"] = "Serviço"
    ws["E9"] = "Quantidade"
    ws["F9"] = "%"

    ws["D9"].font = Font(bold=True)
    ws["E9"].font = Font(bold=True)
    ws["F9"].font = Font(bold=True)

    linha_ranking = 10

    for item in ranking_servicos:
        percentual = (item["total"] / total_servicos * 100) if total_servicos else 0

        ws[f"D{linha_ranking}"] = item["nome_servico"]
        ws[f"E{linha_ranking}"] = item["total"]
        ws[f"F{linha_ranking}"] = f"{percentual:.1f}%"

        linha_ranking += 1

    linha_inicio = linha_ranking + 2

    colunas = [
        'Data',
        'Produtor',
        'Telefone',
        'Propriedade',
        'Localidade',
        'Serviço',
        'Status'
    ]

    for col_index, coluna in enumerate(colunas, start=1):
        cell = ws.cell(row=linha_inicio, column=col_index)
        cell.value = coluna
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    linha_dados = linha_inicio + 1

    for s in servicos:
        ws.append([
            s.data_servico.strftime("%d/%m/%Y") if s.data_servico else "",
            s.propriedade.pessoa.nome,
            s.propriedade.pessoa.telefone or "Não informado",
            getattr(s.propriedade, "nome", "—"),
            s.propriedade.get_localidade_display(),
            s.nome_servico,
            s.status
        ])

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 25
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 25
    ws.column_dimensions["E"].width = 20
    ws.column_dimensions["F"].width = 25
    ws.column_dimensions["G"].width = 15

    wb.save(response)
    return response