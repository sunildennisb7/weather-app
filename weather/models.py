from django.db import models


class Search(models.Model):
    """Places people looked up, so the home page can offer them again."""

    label = models.CharField(max_length=160)
    latitude = models.FloatField()
    longitude = models.FloatField()
    timezone = models.CharField(max_length=64, default="auto")
    count = models.PositiveIntegerField(default=1)
    last_searched = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_searched"]
        constraints = [models.UniqueConstraint(fields=["latitude", "longitude"], name="one_row_per_place")]

    def __str__(self):
        return self.label
