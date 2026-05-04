from rest_framework import serializers
from historique_ametprod.models import HistoriqueAmetProd

class HistoriqueAmetProdSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistoriqueAmetProd
        fields = ('__all__')
