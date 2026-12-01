from django.db import models


class MarketAnalysis(models.Model):
    symbol = models.CharField(max_length=12, unique=True)
    currency = models.CharField(max_length=8, default='BRL')
    source = models.CharField(max_length=180)
    is_synthetic = models.BooleanField(default=True)
    observation_date = models.DateField()
    forecast_date = models.DateField()
    last_close = models.FloatField()
    forecast = models.FloatField()
    metrics = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['symbol']

    @property
    def estimated_change(self):
        return (self.forecast / self.last_close - 1) * 100 if self.last_close else 0
