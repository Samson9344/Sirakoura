# Compte étudiant fictif utilisé pour filmer l'espace étudiant (à lancer avec manage.py shell, en local seulement).
from apps.accounts.models import User
from apps.catalog.models import Diploma, Specialty
from apps.students.models import StudentProfile

u, _ = User.objects.get_or_create(email="amina@exemple.test", defaults={"full_name": "Amina (fictive)"})
u.set_password("MotDePasse-Video-2026")
u.save()
p, _ = StudentProfile.objects.get_or_create(user=u)
p.diploma = Diploma.objects.filter(name="DUT").first()
p.specialty = Specialty.objects.filter(name="Génie civil").first()
p.level = 2
p.track = "obtained"
p.save()
print("Compte de démonstration prêt : amina@exemple.test")
