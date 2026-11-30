# Aplikacja chmurowa do zarzadzania grafikiem pracy

Monorepo zawiera:

- `backend` - API w NestJS z PostgreSQL, JWT, RBAC, grafikami, zamianami zmian i generowaniem `.ics`
- `frontend` - aplikacje SPA w React z Tailwind CSS
- `docker-compose.yml` - uruchomienie lokalne w kontenerach

Projekt jest odwzorowany na podstawie treści pracy inżynierskiej `Praca Inzynierska.pdf`.

## Zakres

- uwierzytelnianie JWT
- autoryzacja RBAC dla ról `ADMIN`, `MANAGER`, `EMPLOYEE`
- zarzadzanie grafikiem i zamianami zmian
- eksport kalendarza `iCalendar (.ics)`
- responsywny frontend SPA

## Uruchomienie

1. Skopiuj zmienne srodowiskowe do `backend/.env` i `frontend/.env`.
2. Uruchom Docker Compose albo osobno backend i frontend.

## Dane testowe

Po uruchomieniu seeda dostępne są konta:

- `admin@grafik.praca` / `123456789`
- `menager@grafik.praca` / `123456789`
- `Pracownik@grafik.praca` / `123456789`

Do zainicjowania danych użyj:

- `cd backend`
- `npx prisma db seed`
