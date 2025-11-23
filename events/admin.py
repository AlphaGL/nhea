from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(Event)
admin.site.register(Category)
admin.site.register(Subcategory)
admin.site.register(Nomination)
admin.site.register(Vote)
admin.site.register(VotingPeriod)
admin.site.register(RSVP)