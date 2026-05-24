# KG Statistics

- Nodes: `12088`
- Edges: `38504`

## Relations

- `learned`: 19622
- `has_concept`: 10300
- `related_to`: 5573
- `belongs_to`: 706
- `difficulty`: 706
- `offered_by`: 703
- `taught_by`: 697
- `concept_prerequisite`: 197

## Related Course Rule

- MOOCCube `prerequisite-dependency` is stored as concept-level `concept_prerequisite` edges.
- `learned` edges come only from `train.csv`; validation and test interactions are not in the training KG.
- Extra `related_to` edges are weak links from tag/concept overlap and same-category support.
- Weak `related_to` edges are not converted into prerequisites.
