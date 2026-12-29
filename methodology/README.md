# How Products evaluates a listing

[The Product Museum](../README.md) · [Buying guide](../guides/README.md) · [Contribute](../CONTRIBUTING.md)

**A listing is a starting point.** The original catalog contains descriptions from a variety of sources. Claims in those descriptions have not been independently verified in this migration.

## What belongs where

- **Goods** are designed for repeated use. This group includes devices, clothing and serviceable equipment. A reusable object can still have a short life.
- **Consumables** are used up, applied or replaced in normal use. Compare quantity, compatibility, packaging and cost per use. They receive no durability score.
- **Brands and sites** describe sources. A brand location does not establish where an individual model was manufactured.
- **Unclassified** is the intake queue for new items that need an editorial decision.

For mixed kits, use the main function. A reusable appliance with disposable filters belongs with goods. A replacement cartridge sold separately belongs with consumables.

## Products Score

Only reviewed reusable goods qualify. A researched entry relies on cited evidence. An owner-tested review must include first-hand observations and how long the reviewer used the exact model. A high score for one version does not transfer to another.

| Criterion | Weight | Evidence to look for |
| --- | ---: | --- |
| Durability | 25% | Long-term use reports, failure patterns, cycle testing |
| Repairability | 20% | Service instructions, tools and access to wear parts |
| Materials | 15% | Construction, joints and documented material specifications |
| Long-term value | 15% | Dated cost comparison including maintenance |
| Warranty | 10% | Model and region-specific terms, exclusions and service process |
| Parts | 10% | Current parts listings, prices and availability |
| Sustainability | 5% | Product-specific disclosures, recovery and take-back options |

For each criterion record a reason, an HTTPS source and an integer from 0 to 5. Use 0 for documented failure, 1 for severe limitations, 2 for below-average performance, 3 for meeting normal expectations, 4 for clear strengths and 5 for exceptional evidence relative to comparable products.

Multiply each rating by its weight and divide the sum by five. Missing evidence means the entry stays unscored. A maintainer must check that each citation actually supports the claim. The validator checks completeness and format only. Revisit reviews when a model, service policy or part changes.
