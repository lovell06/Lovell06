<img src="assets/banner.svg" width="100%" alt="Tran Nguyen Xuan Son. Software engineer in training, working toward solution architecture. The drawing shows Clean Architecture: a domain core, an application ring, and an infrastructure ring whose dependencies point inward.">

<p>
  <a href="https://linkedin.com/in/son-tran-226494405"><img src="assets/button-linkedin.svg" alt="LinkedIn"></a>
  <a href="https://leetcode.com/u/lovell06"><img src="assets/button-leetcode.svg" alt="LeetCode"></a>
  <a href="https://github.com/lovell06/Vendora"><img src="assets/button-vendora.svg" alt="Vendora source code"></a>
</p>

I am a third-year Information Technology student at Ho Chi Minh City University of Education (HCMUE). I build back-end systems in C# and ASP.NET Core, and I aim to become a solution architect. My projects therefore record two things: the design I chose and what that choice costs.

## Main project: Vendora

[Vendora](https://github.com/lovell06/Vendora) is an e-commerce system that I have designed and built alone since August 2026. It has five services, an API gateway and a Blazor storefront.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture-dark.svg">
  <img src="assets/architecture-light.svg" width="100%" alt="Vendora architecture. Clients reach five services through one API gateway. Each service owns a database. Ordering calls Catalog, Inventory and Cart over HTTP. RabbitMQ carries events between services.">
</picture>

### Design decisions

Open a decision to see its reason and its cost.

<details>
<summary><b>Store events with the data before publishing them</b></summary>
<br>

**Context.** If a service saves an order and then crashes before publishing the event, other services never learn about the order.

**Decision.** The service writes the event to an outbox table in the same transaction as the order. A worker publishes it to RabbitMQ. The receiving service records it in an inbox table, which rejects repeated message IDs.

**Cost.** Events arrive after a polling delay. Delivery is at least once, so every handler must tolerate running twice.
</details>

<details>
<summary><b>Reserve stock over HTTP, not through an event</b></summary>
<br>

**Context.** A customer should know immediately whether the items are in stock.

**Decision.** Ordering calls Inventory directly while placing the order, then confirms or rejects the order from the reply.

**Cost.** Customers cannot place orders while Inventory is down. If Ordering fails after the reservation but before its own commit, the stock stays reserved. Vendora does not handle this case yet.
</details>

<details>
<summary><b>Verify tokens with a public key and check revocation at the gateway</b></summary>
<br>

**Context.** Every service must identify the user, but only Identity should be able to issue tokens.

**Decision.** Identity signs tokens with a private key (RS256), and the services verify them with the public key. The gateway also checks a Redis list of revoked tokens, so logging out takes effect at once.

**Cost.** Each authenticated request through the gateway needs a Redis lookup, which makes Redis a dependency of sign-in state.
</details>

<details>
<summary><b>Detect conflicting updates instead of locking rows</b></summary>
<br>

**Context.** Two requests can change the same stock item or order at the same time.

**Decision.** Stock items and orders use PostgreSQL's `xmin` column as a version number. The second write fails if the row has changed since it was read.

**Cost.** The losing request must be retried, which becomes more frequent for popular items.
</details>

**Still missing.** Vendora has no automated tests, distributed tracing or CI pipeline, and the storefront does not cover the ordering workflow.

## How my designs have changed

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/evolution-dark.svg">
  <img src="assets/evolution-light.svg" width="100%" alt="Three projects in order: Flight Manager, a layered C++ program from November 2025; Fast Food Ordering, a modular monolith in .NET from May to July 2026; and Vendora, five .NET services since August 2026.">
</picture>

- [Flight Manager](https://github.com/lovell06/Flight-Manager) was a team project that separated interface, service, repository and core code, with hand-written list and queue structures.
- [Fast Food Ordering System](https://github.com/lovell06/FastFoodOrderingSystem) implements accounts and authentication in one deployable application. I wrote its mediator and its decorators for logging, transactions and caching.
- [Vendora](https://github.com/lovell06/Vendora) splits the domain into services and adds the messaging needed to keep them consistent.

## Activity

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/skyline-dark.svg">
  <img src="https://raw.githubusercontent.com/lovell06/Lovell06/output/skyline-light.svg" width="100%" alt="Contributions in the last year, drawn as one block for each day.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lovell06/Lovell06/output/latest-dark.svg">
  <img src="https://raw.githubusercontent.com/lovell06/Lovell06/output/latest-light.svg" width="100%" alt="The latest commit in each recently updated project.">
</picture>

<sub>Redrawn once a day by a <a href="https://github.com/lovell06/Lovell06/blob/main/.github/workflows/live-widgets.yml">GitHub Actions workflow</a>.</sub>

## Technology

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stack-dark.svg">
  <img src="assets/stack-light.svg" width="100%" alt="Languages: C#, C++, JavaScript. Back end: ASP.NET Core, EF Core, MediatR, YARP. Data: PostgreSQL, Redis. Messaging: RabbitMQ. DevOps: Docker, GitHub Actions, Nginx, Linux.">
</picture>

**Where I use them.** Vendora uses C#, the whole back-end, data and messaging groups, and Docker. The CPU Scheduling Simulator uses JavaScript, Docker, GitHub Actions and Nginx. Flight Manager uses C++.

## Team projects

| Project | My contribution |
| :--- | :--- |
| [CampusMate](https://github.com/quocthai07/campusmate) | ASP.NET Core back-end structure, JWT registration and login, task module |
| [HCMUE Warehouse Management](https://github.com/quocthai07/HCMUE-warehouse-management) | Authentication, inventory transactions, Docker setup |
| [CPU Scheduling Simulator](https://github.com/belongkawaii/OperatingSystemHCMUE) | Round Robin scheduler, unit tests, Docker and GitHub Actions pipeline |
