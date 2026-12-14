import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def usuario_para_clientes_legados(apps, schema_editor):
    """Cliente antigo não tinha conta: ganha um usuário inativo e sem senha, para o
    agendamento continuar valendo sem ninguém conseguir entrar por ele."""
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    Cliente = apps.get_model("agendamentos", "Cliente")
    for cliente in Cliente.objects.filter(usuario__isnull=True):
        cliente.usuario = User.objects.create(
            username=f"legado-{cliente.pk}", is_active=False, password="!"
        )
        cliente.save(update_fields=["usuario"])


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("agendamentos", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="cliente",
            name="usuario",
            field=models.OneToOneField(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="cliente",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(usuario_para_clientes_legados, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="cliente",
            name="usuario",
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="cliente",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RemoveField(model_name="agendamento", name="codigo"),
    ]
