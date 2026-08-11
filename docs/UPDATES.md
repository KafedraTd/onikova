# Обновления через GitHub Releases

Репозиторий релизов: [KafedraTd/onikova](https://github.com/KafedraTd/onikova).

## Как это работает (простыми словами)

1. В программе есть версия (`shared/version.py` → сейчас `1.0.0`).
2. В правом углу меню — кнопка вроде `v1.0.0 · актуально` или `v1.0.0 → v1.1.0 · обновить`.
3. При запуске клиент спрашивает GitHub: «какой последний Release?»
4. Если тег новее локальной версии — кнопка загорается «обновить».
5. Вы «говорите» другу, что можно ставить, **опубликовав Release** (не draft).

База лежит отдельно: `%USERPROFILE%\.ksy_manager\`. Её zip обновления **не затирает**; сервер сам догоняет схему (`ensure_schema`).

## Что класть в каждый Release

| Что | Пример |
|-----|--------|
| Tag | `v1.0.0` (строго `v` + версия из `APP_VERSION`) |
| Title | `KSY Manager 1.0.0` |
| Asset | `KSY-Manager-Director-1.0.0.zip` (из `scripts\pack_release.bat`) |
| Описание | кратко: что нового + «перед обновлением скопируйте `.ksy_manager`» |

Pre-release / draft индикатор **не** считает готовым обновлением (`/releases/latest` их пропускает).

## Ваш цикл после правок

1. Поднять `APP_VERSION` в `shared/version.py` (например `1.0.0` → `1.0.1`).
2. `scripts\build_exe.bat`
3. `scripts\pack_release.bat` → получите `dist\release\KSY-Manager-Director-X.Y.Z.zip`
4. GitHub → Releases → Draft a new release → tag `vX.Y.Z` → прикрепить zip → **Publish release**
5. У друга кнопка сама покажет обновление (нужен интернет).

## Приватный репозиторий

Если API отвечает 404/401, создайте fine-grained или classic token с правом `contents:read` / `repo` и задайте на ПК друга:

```bat
setx KSY_GITHUB_TOKEN "ghp_..."
```

После этого перезапустите клиент.
