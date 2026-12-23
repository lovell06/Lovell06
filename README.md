<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="assets/banner-mobile-dark.svg">
  <source media="(max-width: 700px)" srcset="assets/banner-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" width="100%" alt="Tran Nguyen Xuan Son. Software engineer in training, working toward solution architecture. The drawing shows Clean Architecture: a domain core, an application ring, and an infrastructure ring whose dependencies point inward.">
</picture>

<p align="center">
  <a href="mailto:sontnx06@gmail.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/link-email-dark.svg"><img src="assets/link-email-light.svg" width="64" alt="Email: sontnx06@gmail.com" title="sontnx06@gmail.com"></picture></a>
  <a href="https://linkedin.com/in/son-tran-226494405"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/link-linkedin-dark.svg"><img src="assets/link-linkedin-light.svg" width="64" alt="LinkedIn"></picture></a>
  <a href="https://leetcode.com/u/lovell06"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/link-leetcode-dark.svg"><img src="assets/link-leetcode-light.svg" width="64" alt="LeetCode"></picture></a>
  <a href="https://fb.com/lovell.06"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/link-facebook-dark.svg"><img src="assets/link-facebook-light.svg" width="64" alt="Facebook"></picture></a>
</p>

I build back-end systems with **C# and ASP.NET Core**. I'm a third-year IT student at Ho Chi Minh City University of Education (HCMUE), Vietnam.

My goal is to become a solution architect. I study how tools work and document the trade-offs behind my design decisions.

## Technology

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="assets/stack-mobile-dark.svg">
  <source media="(max-width: 700px)" srcset="assets/stack-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/stack-dark.svg">
  <img src="assets/stack-light.svg" width="100%" alt="Languages: C#, C++, JavaScript. Back end: ASP.NET Core, EF Core, MediatR, YARP. Data: PostgreSQL, Redis. Messaging: RabbitMQ. DevOps: Docker, GitHub Actions, Nginx, Linux.">
</picture>

I use the .NET stack, PostgreSQL, Redis and RabbitMQ in [Vendora](https://github.com/lovell06/Vendora).

## Main project: Vendora

I've been building this online store independently since August 2026. Its Blazor storefront connects to five services through an API gateway.

Each service keeps its domain logic independent of the database, message broker and web framework.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="assets/architecture-mobile-dark.svg">
  <source media="(max-width: 700px)" srcset="assets/architecture-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture-dark.svg">
  <img src="assets/architecture-light.svg" width="100%" alt="Vendora architecture. Clients reach five services through one API gateway. Each service owns a database. Ordering calls Catalog, Inventory and Cart over HTTP. RabbitMQ carries events between services.">
</picture>

### Design decisions

Each decision solves one problem and creates another. Open one to see both.

<details>
<summary><b>Save the event with the order, then publish it</b></summary>
<br>

**Problem.** If Ordering saves an order and crashes before publishing the event, Cart never learns about the order.

**Decision.** Ordering writes the event to an outbox table in the same transaction as the order. A worker publishes it to RabbitMQ, and Cart records it in an inbox table that rejects repeated message IDs.

**Cost.** Each event waits for the next poll, one second by default. A crash can run a handler twice, so every handler must tolerate repetition.
</details>

<details>
<summary><b>Reserve stock with a direct call, not an event</b></summary>
<br>

**Problem.** A customer must learn at once whether the items are in stock.

**Decision.** Ordering calls Inventory over HTTP, then confirms or rejects the order from the reply.

**Cost.** When Inventory is down, nobody can order. If Ordering fails between the reservation and its own commit, the stock stays reserved, and Vendora does not release it yet.
</details>

<details>
<summary><b>Verify tokens in every service, check revocation at the gateway</b></summary>
<br>

**Problem.** Every service must identify the user, but only Identity may issue tokens.

**Decision.** Identity signs tokens with a private key (RS256), and each service verifies them with the public key. The gateway also checks a Redis list of revoked tokens, so logging out takes effect at once.

**Cost.** Every authenticated request needs a Redis lookup. When Redis is down, those requests fail.
</details>

<details>
<summary><b>Detect conflicts instead of locking rows</b></summary>
<br>

**Problem.** Two requests can change the same stock item or order at the same time.

**Decision.** Stock items and orders use PostgreSQL's `xmin` column as a version number. If the row has changed since the request read it, the write fails and the service returns 409 Conflict.

**Cost.** The losing client must retry. The more popular the item, the more often this happens.
</details>

**Still missing.** Automated tests, distributed tracing, a CI pipeline, and storefront pages for orders.

## From one program to five services

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="assets/evolution-mobile-dark.svg">
  <source media="(max-width: 700px)" srcset="assets/evolution-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/evolution-dark.svg">
  <img src="assets/evolution-light.svg" width="100%" alt="Three projects in order: Flight Manager, a layered C++ program from November 2025; Fast Food Ordering, a modular monolith in .NET from May to July 2026; and Vendora, five .NET services since August 2026.">
</picture>

- **[Flight Manager](https://github.com/lovell06/Flight-Manager).** My team split one C++ program into interface, service, repository and core layers, and wrote its own list and queue.
- **[Fast Food Ordering System](https://github.com/lovell06/FastFoodOrderingSystem).** I built accounts and authentication as one deployable application, and wrote the mediator and its logging, transaction and caching decorators by hand.
- **[Vendora](https://github.com/lovell06/Vendora).** I gave each service its own database, and used messages to keep the services consistent.

## How I learn something new

When a topic is new to me, I work through four steps. Here’s how I applied the outbox pattern in Vendora.

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="assets/learning-mobile-dark.svg">
  <source media="(max-width: 700px)" srcset="assets/learning-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/learning-dark.svg">
  <img src="assets/learning-light.svg" width="100%" alt="Four steps in a loop, shown with one example: sending events reliably. Code: write a small version by hand first; I added an outbox table to one small app. Understand: ask why it works and when it breaks; what if an event arrives twice? Build: put the answer into a real project; Vendora uses an outbox, RabbitMQ and an inbox. Improve: find what it costs, then simplify; three outbox copies became one library. Each answer raises the next question.">
</picture>

## Team projects

- **[CampusMate](https://github.com/quocthai07/campusmate)** — I set up the ASP.NET Core backend for this study planner and built JWT registration, login and task management.
- **[HCMUE Warehouse Management](https://github.com/quocthai07/HCMUE-warehouse-management)** — I implemented authentication and inventory transactions and configured Docker.
- **[CPU Scheduling Simulator](https://github.com/belongkawaii/OperatingSystemHCMUE)** — I implemented Round Robin scheduling, wrote unit tests and set up the Docker and GitHub Actions pipeline.

## Activity

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/skyline-mobile-dark.svg">
  <source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/skyline-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/skyline-dark.svg">
  <img src="https://raw.githubusercontent.com/lovell06/Lovell06/output/skyline-light.svg" width="100%" alt="Contributions in the last year, drawn as one block for each day.">
</picture>

<picture>
  <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/latest-mobile-dark.svg">
  <source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/latest-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/latest-dark.svg">
  <img src="https://raw.githubusercontent.com/lovell06/Lovell06/output/latest-light.svg" width="100%" alt="Latest default-branch commits by project, with dates and short commit hashes.">
</picture>

<sub>A <a href="https://github.com/lovell06/Lovell06/blob/main/.github/workflows/live-widgets.yml">GitHub Actions workflow</a> redraws both images once a day.</sub>

<br>

<p align="center"><b>Code. Understand. Build. Improve.</b></p>
