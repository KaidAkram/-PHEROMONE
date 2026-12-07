# Primary-source citation and dataset crosswalk

Checked using the internet tool on **2026-12-04**. Only primary author, publisher, or dataset-maintainer sources support the conclusions below. A successful search-index response is explicitly distinguished from a successful direct page open.

## Bibliography

| Repository citation | Primary evidence | Observed result |
|---|---|---|
| Dorigo, Maniezzo, Colorni (1996), AS | [Author bibliography](https://iridia.ulb.ac.be/~mdorigo/ACO/publications.html) and [IEEE indexed article](https://ieeexplore.ieee.org/abstract/document/484436/) | Matches IEEE Transactions on Systems, Man, and Cybernetics Part B, **26(1):29–41**, 1996. Author page opened; IEEE search index corroborates February 1996/26(1). |
| Dorigo, Gambardella (1997), ACS | [Author bibliography](https://iridia.ulb.ac.be/~mdorigo/ACO/publications.html) | Matches IEEE Transactions on Evolutionary Computation **1(1):53–66**, 1997 and DOI **10.1109/4235.585892**. IEEE DOI direct page returned CAPTCHA/JavaScript challenge; author listing opened. |
| Bullnheimer, Hartl, Strauss (1999) | [Springer publisher article](https://link.springer.com/article/10.1023/A:1018940026670), [Hartl bibliography](https://homepage.univie.ac.at/richard.hartl/publications/) | Matches Annals of Operations Research **89:319–328**, January 1999, DOI **10.1023/A:1018940026670**. Both opened. Volume-only format is exactly the publisher's citation and is acceptable; no issue-number correction is warranted. Full article is subscription-restricted; metadata is public. |
| Clarke, Wright (1964) | [INFORMS publisher article](https://pubsonline.informs.org/doi/abs/10.1287/opre.12.4.568) | Publisher page opened for *Scheduling of Vehicles from a Central Depot to a Number of Delivery Points*, Operations Research **12(4):568–581**, DOI **10.1287/opre.12.4.568**. |
| Uchoa, Pecin, Pessoa, Poggi, Vidal, Subramanian (2017) | [Elsevier final article](https://www.sciencedirect.com/science/article/pii/S0377221716306270) | Indexed publisher result states **EJOR257(3):845–858**, 16 March 2017, DOI **10.1016/j.ejor.2016.08.012**. Final author order is Vidal then Subramanian, matching repository theory. The author preprint has a different last-author order; this does not invalidate the final citation. |

## ACS convention check

[Dorigo, Di Caro, Gambardella author-hosted overview](https://iridia.ulb.ac.be/~mdorigo/Published_papers/All_Dorigo_papers/DorDicGam1999al.pdf) opened successfully. In its ACS section, the local-update target and initial trail are **tau0=1/(n L_nn)**. Therefore `solver/aco.py` using that denominator for ACS follows the cited canonical convention. `docs/theory.md` instead saying ACS uses `1/L_init` is documentation drift, not evidence that code changed canonical ACS to the wrong initial scale.

## CVRPLIB BKS and optimality flags

The original direct CVRPLIB root and several child routes repeatedly returned tool fetch errors. Searches successfully returned the dataset maintainer's indexed instance tables, with crawl age **last week**. The following is indexed corroboration of the manifest snapshot; it is not a successful live download or a newly produced optimum certificate.

Primary tables: [CVRP instance listing](https://galgos.inf.puc-rio.br/cvrplib/en/cvrp/instances), [all-instance listing](https://galgos.inf.puc-rio.br/cvrplib/en/instances), [alternative indexed listing](https://galgos.inf.puc-rio.br/cvrplib/index.php/en/instances?view=vrp).

| Instance | Customers | Fleet column K | Capacity | Observed UB/BKS | Opt column | Local manifest matches |
|---|---:|---:|---:|---:|---|---|
| E-n13-k4 | 12 | 4 | 6000 | 247 | yes | yes |
| P-n16-k8 | 15 | 8 | 35 | 450 | yes | yes |
| B-n31-k5 | 30 | 5 | 100 | 672 | yes | yes |
| A-n32-k5 | 31 | 5 | 100 | 784 | yes | yes |
| F-n72-k4 | 71 | 4 | 30000 | 237 | yes | yes |
| M-n101-k10 | 100 | 10 | 200 | 820 | yes | yes |
| X-n101-k25 | 100 | 25 | 206 | 27591 | yes | yes |
| X-n200-k36 | 199 | 36 | 402 | 58578 | yes | yes |
| ORTEC-n242-k12 | 241 | 12 | 125 | 123750 | no | yes |

The column K in this table must not be read as a universal hard cap across all sets. The maintainer's [CVRP convention page](https://galgos.inf.puc-rio.br/cvrplib/en/cvrp) indexed A/B/E/F as Fixed; the authored [Uchoa preprint](https://optimization-online.org/wp-content/uploads/2014/10/4597.pdf) was opened and independently explains the difference.

## Route-count and naming conventions

The [Uchoa author preprint](https://optimization-online.org/wp-content/uploads/2014/10/4597.pdf), pages 2–4 and 14–16, distinguishes the rounded/fixed-route historical ABEFMP benchmark convention from unrestricted Set X. Set X's filename k encodes **Kmin obtained by solving a bin-packing problem**. It is a lower bound on route count, and is not generally defined to equal the volume bound `ceil(sum demand / Q)`. In the chosen X101/X200 instances those two numbers happen to agree. The preprint's X101 table reports BKS27591 using26 routes, consistent with the local `.sol`.

The same preprint table identifies E-n13-k4's original source as **Dantzig and Ramser (1959)** and lists cost247. Grouping it under the historical E set is normal; calling Christofides/Eilon its original creator is imprecise.

## Local dataset count qualification

The repository has **nine `.vrp` files and eight companion `.sol` files**, because X-n200-k36 has no local `.sol`. `data/manifest.json` correctly marks that solution unverified and its solution path null. `docs/CASE_STUDY.md:92` overstates this as nine `.vrp/.sol` pairs; the checksum of an instance file is not independent verification of a missing solution file.
