from django.db import models
from datetime import date

LOCALIDADE_CHOICES = [

    ("BONFIM", "Bonfim"),
    ("SERRA_GRANDE", "Serra Grande"),
    ("GUEREM", "Guerém"),
    ("GUAIBIM", "Guaibim"),
    ("MARICOABO", "Maricoabo"),
    ("CAJAIBA", "Cajaíba"),
    ("PEDRA_BRANCA", "Pedra Branca"),

    ("AGUA_COMPRIDA", "Água Comprida"),
    ("AGUA_MINERAL", "Água Mineral"),
    ("ALAGOINHAS", "Alagoinhas"),
    ("BAIXA_FRIA", "Baixa Fria"),
    ("BARRA", "Barra"),
    ("CACIMBINHA", "Cacimbinha"),
    ("CAMPO_FORMOSO", "Campo Formoso"),
    ("CANTA_GALO", "Canta Galo"),
    ("CAPAO", "Capão"),
    ("CONTENDAS", "Contendas"),
    ("DERRADEIRA", "Derradeira"),
    ("ENTRONCAMENTO", "Entroncamento"),
    ("FAZENDA_NOVA", "Fazenda Nova"),
    ("JEQUIRICA", "Jequiriçá"),
    ("LAGOA_DA_ONCA", "Lagoa da Onça"),
    ("LAGOA_DO_CURRAL", "Lagoa do Curral"),
    ("MATINHA", "Matinha"),
    ("MONTE_ALEGRE", "Monte Alegre"),
    ("OROBO", "Orobó"),
    ("PIAU", "Piau"),
    ("PONTA_DO_CURRAL", "Ponta do Curral"),
    ("RIACHAO_DA_SERRA", "Riachão da Serra"),
    ("RIO_DO_MEIO", "Rio do Meio"),
    ("SARAPUI", "Sarapuí"),
    ("TABULEIRO_DA_VITORIA", "Tabuleiro da Vitória"),
    ("TABULEIRO_DA_VARZEA", "Tabuleiro da Várzea"),
    ("TERRA_PRETA", "Terra Preta"),
    ("VARZEA", "Várzea"),
    ("VILA_VELHA", "Vila Velha"),
    ]
class Pessoa(models.Model):
    nome = models.CharField(max_length=100, blank=False, null=False)
    data_nascimento = models.DateField(blank=True, null=True)
    endereco = models.CharField(max_length=200, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    telefone = models.CharField(max_length=20, blank=True, null=True)
    def dias_para_aniversario(self):
        hoje = date.today()
        aniversario_este_ano = self.data_nascimento.replace(year=hoje.year)

        if aniversario_este_ano < hoje:
            aniversario_este_ano = aniversario_este_ano.replace(year=hoje.year + 1)

        return (aniversario_este_ano - hoje).days

    def __str__(self):
        return self.nome


    class Meta:
        db_table = 'Pessoa'
        verbose_name = 'Pessoa'
        verbose_name_plural = 'Pessoas'
        ordering = ['nome']


class Propriedade(models.Model):
    pessoa = models.ForeignKey(Pessoa, on_delete=models.CASCADE, related_name='propriedades')
    nome_propriedade = models.CharField(max_length=100, blank=False, null=False)
    localidade = models.CharField(
        max_length=50,
        choices=LOCALIDADE_CHOICES,
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.nome_propriedade} - {self.pessoa.nome}"

    class Meta:
        db_table = 'Propriedade'
        verbose_name = 'Propriedade'
        verbose_name_plural = 'Propriedades'
        ordering = ['pessoa__nome', 'nome_propriedade']