from django import forms

FIELD_CLASS = (
    "block w-full rounded-md border-2 border-blue-500 bg-slate-800 px-3 py-3 "
    "text-base text-blue-300 placeholder:text-gray-400 "
    "focus:border-blue-800 focus:outline-none focus:ring-0 sm:text-sm/6"
)


class MovieReviewForm(forms.Form):
    rating = forms.IntegerField(
        label="Calificación",
        min_value=1,
        max_value=100,
        required=True,
        widget=forms.NumberInput(attrs={
            "class": FIELD_CLASS,
            "placeholder": "Calificación",
        }),
    )
    
    review = forms.CharField(
        label="Reseña",
        min_length=20,
        required=True,
        widget=forms.Textarea(attrs={
            "class": FIELD_CLASS,
            "placeholder": "Escribe tu reseña",
            "rows": 4,
        }),
    )
    title = forms.CharField(
        label="Titulo",
        required=True,
        widget=forms.TextInput(attrs={
            "class": FIELD_CLASS,
            "placeholder": "Titulo",
        }),
    )

class MovieCommentForm(forms.Form):
    review = forms.CharField(
        label="Comentario",
        min_length=20,
        required=True,
        widget=forms.Textarea(attrs={
            "class": FIELD_CLASS,
            "placeholder": "Escribe tu comentario",
            "rows": 4,
        }),
    )
