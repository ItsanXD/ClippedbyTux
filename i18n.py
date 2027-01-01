"""UI translations: English|Deutsch|Русский|Polski|Español"""
import re
LANGS = {"en": "English", "de": "Deutsch", "ru": "Русский", "pl": "Polski", "es": "Español"}
TABLE = """
My Clips|Meine Clips|Мои клипы|Moje klipy|Mis clips
Favorites|Favoriten|Избранное|Ulubione|Favoritos
Folders|Ordner|Папки|Foldery|Carpetas
Profile|Profil|Профиль|Profil|Perfil
Settings|Einstellungen|Настройки|Ustawienia|Ajustes
Ready to clip|Bereit zum Clippen|Готов к записи|Gotowy do nagrania|Listo para grabar
Open clips folder|Clip-Ordner öffnen|Открыть папку клипов|Otwórz folder klipów|Abrir carpeta de clips
Clip now|Jetzt clippen|Сохранить клип|Zapisz klip|Guardar clip
Clips|Clips|Клипы|Klipy|Clips
clips|Clips|клипов|klipów|clips
folders|Ordner|папок|folderów|carpetas
Free space|Freier Speicher|Свободно|Wolne miejsce|Espacio libre
Clip length|Cliplänge|Длина клипа|Długość klipu|Duración
No clips yet.|Noch keine Clips.|Клипов пока нет.|Brak klipów.|Aún no hay clips.
No Favorites yet!|Noch keine Favoriten!|Пока нет избранного!|Brak ulubionych!|¡Aún no hay favoritos!
Your best moments|Deine besten Momente|Ваши лучшие моменты|Twoje najlepsze chwile|Tus mejores momentos
click to play|zum Abspielen klicken|нажмите для просмотра|kliknij, aby odtworzyć|clic para reproducir
Watch|Ansehen|Смотреть|Oglądaj|Ver
Rename|Umbenennen|Переименовать|Zmień nazwę|Renombrar
Delete|Löschen|Удалить|Usuń|Eliminar
Remove|Entfernen|Убрать|Usuń z folderu|Quitar
Unfavorite|Aus Favoriten|Убрать из избранного|Usuń z ulubionych|Quitar favorito
Clipping|Clips aufnehmen|Запись клипов|Nagrywanie|Grabación
How much of the past to save, and the key that saves it.|Wie viel gespeichert wird und mit welcher Taste.|Сколько сохранять и какой клавишей.|Ile zapisać i jakim klawiszem.|Cuánto guardar y con qué tecla.
Clip length (seconds)|Cliplänge (Sekunden)|Длина клипа (сек.)|Długość klipu (s)|Duración (segundos)
Clip shortcut|Tastenkürzel|Горячая клавиша|Skrót klawiszowy|Atajo
Apply shortcut|Kürzel übernehmen|Применить клавишу|Zastosuj skrót|Aplicar atajo
Voice activation|Sprachsteuerung|Голосовое управление|Sterowanie głosem|Activación por voz
Say "Name, clip that". Training helps it recognise your voice.|Sag „Name, clip that“. Training hilft beim Erkennen.|Скажите «Имя, clip that». Тренировка улучшает распознавание.|Powiedz „Nazwa, clip that”. Trening poprawia rozpoznawanie.|Di «Nombre, clip that». El entrenamiento mejora el reconocimiento.
Microphone|Mikrofon|Микрофон|Mikrofon|Micrófono
System default|Systemstandard|По умолчанию|Domyślny|Predeterminado
Voice name|Aktivierungsname|Имя для активации|Nazwa aktywacji|Nombre de activación
Apply name and test|Übernehmen und testen|Применить и проверить|Zastosuj i sprawdź|Aplicar y probar
Voice training|Stimmtraining|Тренировка голоса|Trening głosu|Entrenamiento de voz
Record 5 samples|5 Proben aufnehmen|Записать 5 образцов|Nagraj 5 próbek|Grabar 5 muestras
Audio mix|Audiomix|Микшер|Miks dźwięku|Mezcla de audio
Volume of each source in your saved clips.|Lautstärke jeder Quelle in deinen Clips.|Громкость каждого источника в клипах.|Głośność każdego źródła w klipach.|Volumen de cada fuente en tus clips.
Voice Chat Volume|Sprachchat-Lautstärke|Громкость голосового чата|Głośność czatu głosowego|Volumen del chat de voz
Ingame Volume|Spiellautstärke|Громкость игры|Głośność gry|Volumen del juego
Microphone Volume|Mikrofonlautstärke|Громкость микрофона|Głośność mikrofonu|Volumen del micrófono
Voice chat app|Sprachchat-App|Приложение чата|Aplikacja czatu|App de chat de voz
Play click and clip sounds|Klick- und Clip-Töne|Звуки кнопок и клипов|Dźwięki kliknięć i klipów|Sonidos de clic y clip
App sound volume|App-Tonlautstärke|Громкость звуков приложения|Głośność dźwięków aplikacji|Volumen de la app
Appearance|Aussehen|Внешний вид|Wygląd|Apariencia
Make it yours.|Gestalte es nach deinem Geschmack.|Настройте под себя.|Dostosuj do siebie.|Hazlo tuyo.
Clip layout|Clip-Ansicht|Вид списка|Układ klipów|Vista de clips
List|Liste|Список|Lista|Lista
Grid|Raster|Сетка|Siatka|Cuadrícula
Compact|Kompakt|Компактный|Kompaktowy|Compacto
Outline color|Rahmenfarbe|Цвет контура|Kolor obramowania|Color del borde
Gradient color|Verlaufsfarbe|Цвет градиента|Kolor gradientu|Color del degradado
Choose color…|Farbe wählen…|Выбрать цвет…|Wybierz kolor…|Elegir color…
Reset colors|Farben zurücksetzen|Сбросить цвета|Przywróć kolory|Restablecer colores
Storage and help|Speicher und Hilfe|Хранилище и помощь|Pamięć i pomoc|Almacenamiento y ayuda
Where new clips are saved.|Wo neue Clips gespeichert werden.|Куда сохраняются клипы.|Gdzie zapisywać klipy.|Dónde se guardan los clips.
Folder|Speicherordner|Папка|Folder|Carpeta
Replay tour|Tour wiederholen|Повторить обзор|Powtórz samouczek|Repetir el recorrido
Edit Profile|Profil bearbeiten|Изменить профиль|Edytuj profil|Editar perfil
Bio|Über mich|О себе|O mnie|Biografía
Member Since|Mitglied seit|Участник с|Dołączył(a)|Miembro desde
Clips saved|Gespeicherte Clips|Сохранено клипов|Zapisane klipy|Clips guardados
Create Folder|Ordner erstellen|Создать папку|Utwórz folder|Crear carpeta
Add Clip|Clip hinzufügen|Добавить клип|Dodaj klip|Añadir clip
Delete folder|Ordner löschen|Удалить папку|Usuń folder|Eliminar carpeta
This folder is empty.|Dieser Ordner ist leer.|Эта папка пуста.|Ten folder jest pusty.|Esta carpeta está vacía.
Close|Schließen|Закрыть|Zamknij|Cerrar
Cancel|Abbrechen|Отмена|Anuluj|Cancelar
Back|Zurück|Назад|Wstecz|Atrás
Next / Finish|Weiter / Fertig|Далее / Готово|Dalej / Koniec|Siguiente / Fin
Skip|Überspringen|Пропустить|Pomiń|Omitir
Saving…|Speichern…|Сохранение…|Zapisywanie…|Guardando…
Clip saved|Clip gespeichert|Клип сохранён|Klip zapisany|Clip guardado
Clip failed|Clip fehlgeschlagen|Не удалось сохранить клип|Nie udało się zapisać|Error al guardar
Let people in voice chat make clips|Freunde im Sprachchat dürfen clippen|Участники голосового чата могут сохранять клипы|Osoby na czacie głosowym mogą robić klipy|Permitir que el chat de voz cree clips
Listening to voice chat|Hört den Sprachchat|Слушаю голосовой чат|Nasłuchuję czatu głosowego|Escuchando el chat de voz
Waiting for the voice chat app|Warte auf die Sprachchat-App|Жду приложение голосового чата|Czekam na aplikację czatu|Esperando la app de chat de voz
Liquid Glass theme|Liquid-Glass-Design|Тема «жидкое стекло»|Motyw Liquid Glass|Tema Liquid Glass
"""
TOUR = {
"My Clips: your saved clips. Hover one to reveal ☆.": "Deine gespeicherten Clips. Für ☆ mit der Maus darüberfahren.|Ваши клипы. Наведите курсор, чтобы увидеть ☆.|Twoje klipy. Najedź kursorem, aby zobaczyć ☆.|Tus clips. Pasa el ratón para ver ☆.",
"Favorites: clips you starred.": "Clips mit Stern.|Клипы со звездой.|Klipy z gwiazdką.|Clips marcados con estrella.",
"Folders: press Create Folder, then open it and use Add Clip.": "Ordner erstellen, öffnen und Clips hinzufügen.|Создайте папку, откройте её и добавьте клипы.|Utwórz folder, otwórz go i dodaj klipy.|Crea una carpeta, ábrela y añade clips.",
"Profile: your profile card. Edit it here.": "Deine Profilkarte, hier bearbeiten.|Ваш профиль, здесь его можно изменить.|Twój profil, tu go edytujesz.|Tu perfil, edítalo aquí.",
"Hover here for a quick look at your profile.": "Hier siehst du kurz dein Profil.|Наведите, чтобы увидеть профиль.|Najedź, aby zobaczyć profil.|Pasa el ratón para ver tu perfil.",
"Settings, where everything below lives.": "Hier sind alle Einstellungen.|Все настройки здесь.|Tu są wszystkie ustawienia.|Aquí están todos los ajustes.",
"Pick 15, 30, 45 or 60 seconds.": "Wähle 15, 30, 45 oder 60 Sekunden.|Выберите 15, 30, 45 или 60 секунд.|Wybierz 15, 30, 45 lub 60 sekund.|Elige 15, 30, 45 o 60 segundos.",
"Type your voice name, then press the test button below.": "Namen eingeben und unten testen.|Введите имя и проверьте кнопкой ниже.|Wpisz nazwę i sprawdź przyciskiem niżej.|Escribe el nombre y pruébalo abajo.",
"Voice training: say five short phrases so it learns how you sound.": "Stimmtraining: sprich fünf kurze Sätze.|Тренировка: произнесите пять коротких фраз.|Trening: powiedz pięć krótkich zdań.|Entrenamiento: di cinco frases cortas.",
"Or set a keyboard shortcut.": "Oder lege ein Tastenkürzel fest.|Или задайте горячую клавишу.|Albo ustaw skrót klawiszowy.|O define un atajo.",
"Mix voice chat, game and mic volumes.": "Mische Chat, Spiel und Mikrofon.|Настройте громкость чата, игры и микрофона.|Ustaw głośność czatu, gry i mikrofonu.|Ajusta chat, juego y micrófono.",
"Scroll here for layout, outline colors and storage.": "Weiter unten: Ansicht, Farben und Speicher.|Ниже: вид, цвета и хранилище.|Niżej: układ, kolory i pamięć.|Más abajo: vista, colores y almacenamiento.",
}
ROWS = {r.split("|")[0]: r.split("|") for r in TABLE.strip().splitlines()}
ROWS.update({k: [k] + v.split("|") for k, v in TOUR.items()})
current = "en"

def T(text):
    lead, rest = re.match(r"^(\W*)(.*)$", text, re.S).groups()  # keep leading icons
    row = ROWS.get(rest)
    return lead + row[list(LANGS).index(current)] if row else text
