# Requisite evaluator adjudication sheet

Decide for each scenario, from the published rule and the record shown, whether the student is **permitted** to enrol in the subject. Check the rule against the live eVOP page at the link given. Record your verdict as one JSON line per scenario in `verdicts.jsonl`:

```
{"scenario_id": "S1000049-42820", "permitted": true, "note": ""}
```

Do not open `key.jsonl` until every verdict is written.

## 1. S1000021-42850

Student S1000021 asks to enrol in **42850**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42850

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 42824 (3cp, 2024-AUT)
- Currently enrolled: 42897
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: none published

**Verdict:** permitted / not permitted. Reason:

## 2. S1000017-42098

Student S1000017 asks to enrol in **42098**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42098

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32027 (6cp, 2024-AUT), 32146 (6cp, 2024-SPR)
- Currently enrolled: 95566
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32146 Data Visualisation and Visual Analytics |

**Verdict:** permitted / not permitted. Reason:

## 3. S1000012-42097

Student S1000012 asks to enrol in **42097**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42097

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32405 (6cp, 2024-AUT), 32509 (6cp, 2024-SPR), 32998 (6cp, 2025-AUT), 37012 (2cp, 2025-SPR), 42000 (6cp, 2024-AUT), 42891 (6cp, 2024-SPR), 95563 (6cp, 2025-AUT)
- Currently enrolled: 42896
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32146 Data Visualisation and Visual Analytics |

**Verdict:** permitted / not permitted. Reason:

## 4. S1000023-32541

Student S1000023 asks to enrol in **32541**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32541

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32118 (6cp, 2024-AUT), 32310 (6cp, 2024-SPR), 32541 (6cp, 2025-AUT), 42000 (6cp, 2025-SPR), 42145 (2cp, 2024-AUT)
- Currently enrolled: 32531
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g))`
- Anti-requisite rule: `(1 AND 2 AND 3 AND 4)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into Master's Coursework owned by FEIT |
| 1a | admission | Admission into Master's Combined Coursework owned by FEIT |
| 1b | admission | Admission into Master's Combined Coursework co-owned by FEIT |
| 1c | admission | Admission into Grad Dip New Area of Study owned by FEIT |
| 1d | admission | Admission into Grad Dip Extending Previous Area of Study owned by FEIT |
| 1e | admission | Admission into Graduate Certificate owned by FEIT |
| 1f | admission | Admission into C22029 Exchange Postgraduate |
| 1g | admission | Admission into C50007 Study Abroad Postgraduate |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 31272 Project Management and the Professional |
| 2 | unknown | 31454 Project Management and the Professional |
| 3 | unknown | 31478 Project Management and Quality Assurance |
| 4 | unknown | 49002 Managing Projects |

**Verdict:** permitted / not permitted. Reason:

## 5. S1000006-42028

Student S1000006 asks to enrol in **42028**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42028

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 42177 (6cp, 2024-AUT), 42823 (2cp, 2024-SPR), 42891 (6cp, 2025-AUT)
- Currently enrolled: 42889
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 31250 Introduction to Data Analytics |
| 1a | academic | 32130 Fundamentals of Data Analytics |
| 1b | academic | 36106 Machine Learning Algorithms and Applications |
| 1c | academic | Must have completed at least 48 credit points in  spk(s): C04379 - Master of Business Analytics (Extension) |

**Verdict:** permitted / not permitted. Reason:

## 6. S1000037-32547

Student S1000037 asks to enrol in **32547**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32547

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32004 (6cp, 2024-AUT), 42822 (2cp, 2024-SPR)
- Currently enrolled: 57304
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k OR 1l))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into Masters Coursework courses owned by Faculty of Engineering and Information Technology |
| 1a | admission | Admission into Master's Combined Coursework courses owned by Faculty of Engineering and Information Technology |
| 1b | admission | Admission into Graduate Certificate courses owned by Faculty of Engineering and Information Technology |
| 1c | admission | Admission into Graduate Diploma Extending Previous Area of Study courses owned by FEIT |
| 1d | admission | Admission into Graduate Diploma New Area of Study courses owned by FEIT |
| 1e | admission | Admission into SMJ02038 Information Technology Sub-major MBA |
| 1f | admission | Admission into C22029 Exchange Postgraduate |
| 1g | admission | Admission into C50007 Study Abroad Postgraduate |
| 1h | admission | Admission into Master's Coursework owned by TD School |
| 1i | admission | Admission into Grad Dip Extending Previous Area of Study owned by TD School |
| 1j | admission | Admission into Grad Dip New Area of Study owned by TD School |
| 1k | admission | Admission into Graduate Certificate owned by TD School |
| 1l | admission | Admission into MAJ02902 36cp Information Technology Major MBA |

**Verdict:** permitted / not permitted. Reason:

## 7. S1000009-57304

Student S1000009 asks to enrol in **57304**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=57304

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32130 (6cp, 2024-AUT), 32548 (6cp, 2024-SPR), 32570 (6cp, 2025-AUT), 40005 (6cp, 2025-SPR), 42000 (6cp, 2024-AUT), 42893 (2cp, 2024-SPR), 95563 (6cp, 2025-AUT)
- Currently enrolled: 32569
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k))`
- Anti-requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into MAJ10053 Artificial Intelligence and Data Analytics major |
| 1a | admission | Admission into C06147 Graduate Diploma in Artificial Intelligence |
| 1b | admission | Admission into C04443 Master of Artificial Intelligence |
| 1c | admission | Admission into MAJ02084 Data Analytics Major |
| 1d | admission | Admission into C10471 Bachelor of Cybersecurity |
| 1e | admission | Admission into C10472 Bachelor of Criminology Bachelor of Cybersecurity |
| 1f | admission | Admission into C10473 Bachelor of Cybersecurity Bachelor of International Studies |
| 1g | admission | Admission into C04431 Master of Cybersecurity (Extension) |
| 1h | admission | Admission into C04430 Master of Cybersecurity |
| 1i | admission | Admission into C10474 Bachelor of Artificial Intelligence |
| 1j | admission | Admission into C10475 Bachelor of Artificial Intelligence Bachelor of International Studies |
| 1k | admission | Admission into C04462 Master of Strategic Communication (Extension) |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 570100 Data Ethics and Regulation |

**Verdict:** permitted / not permitted. Reason:

## 8. S1000015-49227

Student S1000015 asks to enrol in **49227**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=49227

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32027 (6cp, 2024-AUT), 32547 (6cp, 2024-SPR), 42900 (6cp, 2025-AUT)
- Currently enrolled: 49227
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(((1 OR 1a OR 1b OR 1c OR 1d OR 1e)) OR ((2 OR 2a OR 2b OR 2c OR 2d OR 2e OR 2f OR 2g OR 2h OR 2i)))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | Must have completed at least 120 credit points in  Bachelor's Degree owned by FEIT |
| 2 | admission | Admission into Master's Coursework Degree owned by FEIT |
| 1a | academic | Must have completed at least 120 credit points in  Bachelor's Honours Embedded Degree owned by FEIT |
| 1b | academic | Must have completed at least 120 credit points in  Bachelor's Combined Degree owned by FEIT |
| 1c | academic | Must have completed at least 120 credit points in  Bachelor's Combined Degree co-owned by FEIT |
| 1d | academic | Must have completed at least 120 credit points in  Bachelor's Combined Honours Degree owned by FEIT |
| 1e | academic | Must have completed at least 120 credit points in  Bachelor's Combined Honours Degree co-owned by FEIT |
| 2a | admission | Admission into Master's Combined Coursework Degree owned by FEIT |
| 2b | admission | Admission into Master's Combined Coursework Degree co-owned by FEIT |
| 2c | admission | Admission into Graduate Diploma Extending Previous Area of Study owned by FEIT |
| 2d | admission | Admission into Graduate Diploma New Area of Study owned by FEIT |
| 2e | admission | Admission into Graduate Certificate owned by FEIT |
| 2f | admission | Admission into C22029 Exchange Postgraduate |
| 2g | admission | Admission into C50007 Study Abroad Postgraduate |
| 2h | admission | Admission into MAJ02902 36cp Information Technology Major MBA |
| 2i | admission | Admission into SMJ02038 Information Technology Sub-major MBA |

**Verdict:** permitted / not permitted. Reason:

## 9. S1000045-32933

Student S1000045 asks to enrol in **32933**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32933

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32027 (6cp, 2024-AUT), 42037 (6cp, 2024-SPR), 42097 (2cp, 2025-AUT), 42144 (2cp, 2025-SPR), 42893 (2cp, 2024-AUT), 49202 (6cp, 2024-SPR), 95563 (6cp, 2025-AUT)
- Currently enrolled: 42899
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(1 AND (2 OR 2a OR 2b OR 2c OR 2d OR 2e OR 2f))`
- Anti-requisite rule: `(1 AND 2)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32144 Technology Research Preparation |
| 2 | admission | Admission into Master's Coursework courses owned by FEIT |
| 2a | admission | Admission into Master's Combined Coursework courses owned by FEIT |
| 2b | admission | Admission into Graduate Diploma Extending Previous Area of Study owned by FEIT |
| 2c | admission | Admission into Graduate Diploma New Area of Study owned by FEIT |
| 2d | admission | Admission Graduate Certificate courses owned by FEIT |
| 2e | admission | Admission into MAJ02902 36cp Information Technology Major MBA |
| 2f | admission | Admission into SMJ02038 Information Technology Sub-major MBA |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 32932 Management Research Project |
| 2 | unknown | 32934 Research Project |

**Verdict:** permitted / not permitted. Reason:

## 10. S1000043-42036

Student S1000043 asks to enrol in **42036**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42036

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32003 (6cp, 2024-AUT), 32146 (6cp, 2024-SPR), 32548 (6cp, 2025-AUT), 42897 (2cp, 2025-SPR), 43031 (6cp, 2024-AUT), 57304 (6cp, 2024-SPR)
- Currently enrolled: 42028
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1) OR (2 AND (3 OR 3a OR 3b)))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32548 Cybersecurity |
| 2 | academic | 48730 Cybersecurity |
| 3 | academic | Must have completed at least 30 credit points in 30.0000000000 Credit Points spk(s): MAJ03445 - Networking and Cybersecurity major BSc |
| 3a | admission | Admission into STM91737 42cp Cybersecurity Core |
| 3b | admission | Admission into STM91949 48cp Cybersecurity core |

**Verdict:** permitted / not permitted. Reason:

## 11. S1000040-32146

Student S1000040 asks to enrol in **32146**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32146

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 42000 (6cp, 2024-AUT)
- Currently enrolled: 32040
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 AND (2 OR 2a OR 2b)) OR (3) OR (4) OR (5) OR (6))`
- Anti-requisite rule: `(1 AND 2 AND 3)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 31250 Introduction to Data Analytics |
| 2 | academic | 48024 Programming 2 |
| 3 | academic | 32130 Fundamentals of Data Analytics |
| 4 | academic | 26776 Foundations of Business Analytics |
| 5 | academic | 22804 Business Analytics Foundations |
| 6 | academic | 31266 Introduction to Information Systems |
| 2a | academic | 43031 Python Programming for Data Processing |
| 2b | academic | 41040 Introduction to Artificial Intelligence |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 320146 Data Visualisation and Visual Analytics |
| 2 | unknown | 321146 Data Visualisation and Visual Analytics |
| 3 | unknown | 329146 Data Visualisation and Visual Analytics |

**Verdict:** permitted / not permitted. Reason:

## 12. S1000049-42820

Student S1000049 asks to enrol in **42820**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42820

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32146 (6cp, 2024-AUT), 42891 (6cp, 2024-SPR), 43011 (6cp, 2025-AUT)
- Currently enrolled: 32516
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: none published
- Anti-requisite rule: `(1 AND 2)`

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 31250 Introduction to Data Analytics |
| 2 | unknown | 32130 Fundamentals of Data Analytics |

**Verdict:** permitted / not permitted. Reason:

## 13. S1000036-42097

Student S1000036 asks to enrol in **42097**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42097

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32509 (6cp, 2024-AUT), 32571 (6cp, 2024-SPR), 42177 (6cp, 2025-AUT), 42850 (6cp, 2025-SPR), 42897 (2cp, 2024-AUT)
- Currently enrolled: 95563
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32146 Data Visualisation and Visual Analytics |

**Verdict:** permitted / not permitted. Reason:

## 14. S1000024-32571

Student S1000024 asks to enrol in **32571**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32571

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32040 (6cp, 2024-AUT), 42894 (2cp, 2024-SPR), 43011 (6cp, 2025-AUT)
- Currently enrolled: 42890
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into Master's Coursework courses owned by FEIT |
| 1a | admission | Admission into Master's Combined Coursework courses owned by FEIT |
| 1b | admission | Admission into Grad Dip Extending Previous Area of Study owned by FEIT |
| 1c | admission | Admission into Grad Dip New Area of Study owned by FEIT |
| 1d | admission | Admission Graduate Certificate courses owned by FEIT |
| 1e | admission | Admission into C22029 Exchange Postgraduate |
| 1f | admission | Admission into C50007 Study Abroad Postgraduate |
| 1g | admission | Admission into MAJ02902 36cp Information Technology Major MBA |
| 1h | admission | Admission into SMJ02038 Information Technology Sub-major MBA |

**Verdict:** permitted / not permitted. Reason:

## 15. S1000050-40005

Student S1000050 asks to enrol in **40005**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=40005

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: none
- Currently enrolled: 42097
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 42889 iOS Application Development |
| 1a | academic | 41889 Application Development in the iOS Environment |

**Verdict:** permitted / not permitted. Reason:

## 16. S1000008-32547

Student S1000008 asks to enrol in **32547**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32547

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: none
- Currently enrolled: 42900
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k OR 1l))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into Masters Coursework courses owned by Faculty of Engineering and Information Technology |
| 1a | admission | Admission into Master's Combined Coursework courses owned by Faculty of Engineering and Information Technology |
| 1b | admission | Admission into Graduate Certificate courses owned by Faculty of Engineering and Information Technology |
| 1c | admission | Admission into Graduate Diploma Extending Previous Area of Study courses owned by FEIT |
| 1d | admission | Admission into Graduate Diploma New Area of Study courses owned by FEIT |
| 1e | admission | Admission into SMJ02038 Information Technology Sub-major MBA |
| 1f | admission | Admission into C22029 Exchange Postgraduate |
| 1g | admission | Admission into C50007 Study Abroad Postgraduate |
| 1h | admission | Admission into Master's Coursework owned by TD School |
| 1i | admission | Admission into Grad Dip Extending Previous Area of Study owned by TD School |
| 1j | admission | Admission into Grad Dip New Area of Study owned by TD School |
| 1k | admission | Admission into Graduate Certificate owned by TD School |
| 1l | admission | Admission into MAJ02902 36cp Information Technology Major MBA |

**Verdict:** permitted / not permitted. Reason:

## 17. S1000005-57304

Student S1000005 asks to enrol in **57304**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=57304

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32310 (6cp, 2024-AUT), 42028 (6cp, 2024-SPR), 42146 (2cp, 2025-AUT), 42822 (2cp, 2025-SPR), 42892 (2cp, 2024-AUT)
- Currently enrolled: 40005
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k))`
- Anti-requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into MAJ10053 Artificial Intelligence and Data Analytics major |
| 1a | admission | Admission into C06147 Graduate Diploma in Artificial Intelligence |
| 1b | admission | Admission into C04443 Master of Artificial Intelligence |
| 1c | admission | Admission into MAJ02084 Data Analytics Major |
| 1d | admission | Admission into C10471 Bachelor of Cybersecurity |
| 1e | admission | Admission into C10472 Bachelor of Criminology Bachelor of Cybersecurity |
| 1f | admission | Admission into C10473 Bachelor of Cybersecurity Bachelor of International Studies |
| 1g | admission | Admission into C04431 Master of Cybersecurity (Extension) |
| 1h | admission | Admission into C04430 Master of Cybersecurity |
| 1i | admission | Admission into C10474 Bachelor of Artificial Intelligence |
| 1j | admission | Admission into C10475 Bachelor of Artificial Intelligence Bachelor of International Studies |
| 1k | admission | Admission into C04462 Master of Strategic Communication (Extension) |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 570100 Data Ethics and Regulation |

**Verdict:** permitted / not permitted. Reason:

## 18. S1000003-32998

Student S1000003 asks to enrol in **32998**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32998

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32520 (6cp, 2024-AUT), 42889 (6cp, 2024-SPR), 42899 (2cp, 2025-AUT), 95563 (6cp, 2025-SPR)
- Currently enrolled: 37014
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1) OR ((2 OR 2a OR 2b OR 2c OR 2d OR 2e OR 2f OR 2g OR 2h OR 2i)))`
- Anti-requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32555 Fundamentals of Software Development |
| 2 | admission | Admission into C11145 Graduate Certificate in Internetworking |
| 2a | admission | Admission into C07080 Graduate Diploma in Internetworking |
| 2b | admission | Admission into C04160 Master of Science in Internetworking |
| 2c | admission | Admission into C04224 Master of Science in Internetworking (Extension) |
| 2d | admission | Admission into C04296 Master of Information Technology (Extension) |
| 2e | admission | Admission into MAJ03486 Software Systems Engineering Major |
| 2f | admission | Admission into STM90894 Software Systems Engineering Stream GDE |
| 2g | admission | Admission into STM90908 Software Systems Engineering Stream GCE |
| 2h | admission | Admission into C22029 Exchange Postgraduate |
| 2i | admission | Admission into C50007 Study Abroad Postgraduate |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 31927 Application Development with .NET |

**Verdict:** permitted / not permitted. Reason:

## 19. S1000040-32011

Student S1000040 asks to enrol in **32011**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32011

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 42000 (6cp, 2024-AUT)
- Currently enrolled: 32040
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1) OR (2 AND 3))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32524 LANS and Routing |
| 2 | academic | 31277 Routing and Switching Essentials |
| 3 | academic | Must have completed at least 30 credit points in  spk(s): MAJ03445 - Networking and Cybersecurity major BSc |

**Verdict:** permitted / not permitted. Reason:

## 20. S1000025-43030

Student S1000025 asks to enrol in **43030**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=43030

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32011 (6cp, 2024-AUT)
- Currently enrolled: 32513
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k OR 1l OR 1m OR 1n OR 1o OR 1p OR 1q OR 1r) AND 2) OR ((3 OR 3a OR 3b)))`
- Anti-requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | Must have completed at least 42 credit points in  C09088 - Bachelor of Information Technology Bachelor of Laws (Honours) |
| 2 | academic | 31265 Communication for IT Professionals |
| 3 | admission | Admission into C11142 Graduate Certificate in Information Technology |
| 1a | academic | Must have completed at least 42 credit points in  C10239 - Bachelor of Information Technology Bachelor of International Studies |
| 1b | academic | Must have completed at least 42 credit points in  C10143 - Bachelor of Information Technology (Co-op) |
| 1c | academic | Must have completed at least 42 credit points in  C10148 - Bachelor of Information Technology |
| 1d | academic | Must have completed at least 42 credit points in  C10219 - Bachelor of Information Technology Bachelor of Business |
| 1e | academic | Must have completed at least 42 credit points in  C10229 - Bachelor of Games Development |
| 1f | academic | Must have completed at least 42 credit points in  C10245 - Bachelor of Information Technology Bachelor of Laws |
| 1g | academic | Must have completed at least 42 credit points in  C10327 - Bachelor of Information Technology Bachelor of Creative Intelligence and Innovation |
| 1h | academic | Must have completed at least 42 credit points in  C10345 - Bachelor of Information Technology Diploma Information Technology Professional Practice |
| 1i | academic | Must have completed at least 42 credit points in  C10471 - Bachelor of Cybersecurity |
| 1j | academic | Must have completed at least 42 credit points in  C10472 - Bachelor of Criminology Bachelor of Cybersecurity |
| 1k | academic | Must have completed at least 42 credit points in  C10473 - Bachelor of Cybersecurity Bachelor of International Studies |
| 1l | academic | Must have completed at least 42 credit points in  C10474 - Bachelor of Artificial Intelligence |
| 1m | academic | Must have completed at least 42 credit points in  C10475 - Bachelor of Artificial Intelligence Bachelor of International Studies |
| 1n | academic | Must have completed at least 42 credit points in  C10484 - Bachelor of Information Technology Bachelor of Sustainability and Environment |
| 1o | academic | Must have completed at least 42 credit points in  C09119 - Bachelor of Computing Science (Honours) |
| 1p | academic | Must have completed at least 42 credit points in  C10476 - Bachelor of Computing Science |
| 1q | academic | Must have completed at least 42 credit points in  C10490 - Bachelor of Artificial Intelligence |
| 1r | academic | Must have completed at least 42 credit points in  C10491 - Bachelor of Information Technology |
| 3a | admission | Admission into C04295 Master of Information Technology |
| 3b | admission | Admission into C04296 Master of Information Technology (Extension) |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 439030 Professional Practice in Computing |

**Verdict:** permitted / not permitted. Reason:

## 21. S1000006-42036

Student S1000006 asks to enrol in **42036**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42036

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 42177 (6cp, 2024-AUT), 42823 (2cp, 2024-SPR), 42891 (6cp, 2025-AUT)
- Currently enrolled: 42889
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1) OR (2 AND (3 OR 3a OR 3b)))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32548 Cybersecurity |
| 2 | academic | 48730 Cybersecurity |
| 3 | academic | Must have completed at least 30 credit points in 30.0000000000 Credit Points spk(s): MAJ03445 - Networking and Cybersecurity major BSc |
| 3a | admission | Admission into STM91737 42cp Cybersecurity Core |
| 3b | admission | Admission into STM91949 48cp Cybersecurity core |

**Verdict:** permitted / not permitted. Reason:

## 22. S1000017-42893

Student S1000017 asks to enrol in **42893**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42893

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32027 (6cp, 2024-AUT), 32146 (6cp, 2024-SPR)
- Currently enrolled: 95566
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: none published

**Verdict:** permitted / not permitted. Reason:

## 23. S1000042-42894

Student S1000042 asks to enrol in **42894**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=42894

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 37013 (2cp, 2024-AUT), 95566 (6cp, 2024-SPR)
- Currently enrolled: 42096
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 42820 Machine Learning Foundations |

**Verdict:** permitted / not permitted. Reason:

## 24. S1000042-32531

Student S1000042 asks to enrol in **32531**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32531

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 37013 (2cp, 2024-AUT), 95566 (6cp, 2024-SPR)
- Currently enrolled: 42096
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k OR 1l OR 1m OR 1n OR 1o OR 1p))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32557 Enabling Enterprise Information Systems |
| 1a | admission | Admission into C04296 Master of Information Technology (Extension) |
| 1b | admission | Admission into C04297 Master of Information Technology (Advanced) |
| 1c | admission | Admission into C11142 Graduate Certificate in Information Technology |
| 1d | admission | Admission into C04405 Master of Information Systems |
| 1e | admission | Admission into C04402 Master of Information Systems (Advanced) |
| 1f | admission | Admission into C04401 Master of Information Systems (Extension) |
| 1g | admission | Admission into C11298 Graduate Certificate in Professional Practice |
| 1h | admission | Admission into C06136 Graduate Diploma in Professional Practice |
| 1i | admission | Admission into C04404 Master of Professional Practice |
| 1j | admission | Admission into C04406 Master of Technology |
| 1k | admission | Admission into C06137 Graduate Diploma in Technology |
| 1l | admission | Admission into C11301 Graduate Certificate in Technology |
| 1m | admission | Admission into C22029 Exchange Postgraduate |
| 1n | admission | Admission into C50007 Study Abroad Postgraduate |
| 1o | academic | MAJ02902 36cp Information Technology Major MBA |
| 1p | academic | SMJ02038 Information Technology Sub-major MBA |

**Verdict:** permitted / not permitted. Reason:

## 25. S1000004-40005

Student S1000004 asks to enrol in **40005**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=40005

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32144 (6cp, 2024-AUT)
- Currently enrolled: 49680
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 42889 iOS Application Development |
| 1a | academic | 41889 Application Development in the iOS Environment |

**Verdict:** permitted / not permitted. Reason:

## 26. S1000046-32547

Student S1000046 asks to enrol in **32547**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32547

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32040 (6cp, 2024-AUT), 32130 (6cp, 2024-SPR), 32541 (6cp, 2025-AUT), 42218 (2cp, 2025-SPR), 49003 (6cp, 2024-AUT), 95563 (6cp, 2024-SPR)
- Currently enrolled: 32933
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k OR 1l))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into Masters Coursework courses owned by Faculty of Engineering and Information Technology |
| 1a | admission | Admission into Master's Combined Coursework courses owned by Faculty of Engineering and Information Technology |
| 1b | admission | Admission into Graduate Certificate courses owned by Faculty of Engineering and Information Technology |
| 1c | admission | Admission into Graduate Diploma Extending Previous Area of Study courses owned by FEIT |
| 1d | admission | Admission into Graduate Diploma New Area of Study courses owned by FEIT |
| 1e | admission | Admission into SMJ02038 Information Technology Sub-major MBA |
| 1f | admission | Admission into C22029 Exchange Postgraduate |
| 1g | admission | Admission into C50007 Study Abroad Postgraduate |
| 1h | admission | Admission into Master's Coursework owned by TD School |
| 1i | admission | Admission into Grad Dip Extending Previous Area of Study owned by TD School |
| 1j | admission | Admission into Grad Dip New Area of Study owned by TD School |
| 1k | admission | Admission into Graduate Certificate owned by TD School |
| 1l | admission | Admission into MAJ02902 36cp Information Technology Major MBA |

**Verdict:** permitted / not permitted. Reason:

## 27. S1000042-57304

Student S1000042 asks to enrol in **57304**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=57304

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 37013 (2cp, 2024-AUT), 95566 (6cp, 2024-SPR)
- Currently enrolled: 42096
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g OR 1h OR 1i OR 1j OR 1k))`
- Anti-requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into MAJ10053 Artificial Intelligence and Data Analytics major |
| 1a | admission | Admission into C06147 Graduate Diploma in Artificial Intelligence |
| 1b | admission | Admission into C04443 Master of Artificial Intelligence |
| 1c | admission | Admission into MAJ02084 Data Analytics Major |
| 1d | admission | Admission into C10471 Bachelor of Cybersecurity |
| 1e | admission | Admission into C10472 Bachelor of Criminology Bachelor of Cybersecurity |
| 1f | admission | Admission into C10473 Bachelor of Cybersecurity Bachelor of International Studies |
| 1g | admission | Admission into C04431 Master of Cybersecurity (Extension) |
| 1h | admission | Admission into C04430 Master of Cybersecurity |
| 1i | admission | Admission into C10474 Bachelor of Artificial Intelligence |
| 1j | admission | Admission into C10475 Bachelor of Artificial Intelligence Bachelor of International Studies |
| 1k | admission | Admission into C04462 Master of Strategic Communication (Extension) |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 570100 Data Ethics and Regulation |

**Verdict:** permitted / not permitted. Reason:

## 28. S1000015-49016

Student S1000015 asks to enrol in **49016**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=49016

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32027 (6cp, 2024-AUT), 32547 (6cp, 2024-SPR), 42900 (6cp, 2025-AUT)
- Currently enrolled: 49227
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(((1 OR 1a OR 1b OR 1c OR 1d OR 1e OR 1f OR 1g)) OR ((2 OR 2a OR 2b OR 2c OR 2d)) OR ((3 OR 3a OR 3b OR 3c OR 3d)))`
- Anti-requisite rule: `(1 AND 2)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | admission | Admission into Master's Coursework owned by FEIT |
| 2 | academic | Must have completed at least 120 credit points in 120.0000000000 Credit Points spk(s): C10061 - Bachelor of Engineering Diploma Engineering Practice |
| 3 | admission | Admission into C04392 Master of Forensic Science (Extension) |
| 1a | admission | Admission into Master's Combined Coursework owned by FEIT |
| 1b | admission | Admission into Grad Dip Extending Previous Area of Study owned by FEIT |
| 1c | admission | Admission into Grad Dip New Area of Study owned by FEIT |
| 1d | admission | Admission into Graduate Certificate owned by FEIT |
| 1e | admission | Admission into Master's Combined Coursework co-owned by FEIT |
| 1f | admission | Admission into MAJ02902 36cp Information Technology Major MBA |
| 1g | admission | Admission into SMJ02038 Information Technology Sub-major MBA |
| 2a | academic | Must have completed at least 120 credit points in 120.0000000000 Credit Points spk(s): C10066 - Bachelor of Engineering Science |
| 2b | academic | Must have completed at least 120 credit points in 120.0000000000 Credit Points spk(s): C10067 - Bachelor of Engineering |
| 2c | academic | Must have completed at least 120 credit points in 120.0000000000 Credit Points spk(s): C09067 - Bachelor of Engineering (Honours) Diploma Professional Engineering Practice |
| 2d | academic | Must have completed at least 120 credit points in 120.0000000000 Credit Points spk(s): C09066 - Bachelor of Engineering (Honours) |
| 3a | admission | Admission into C04390 Master of Medical Biotechnology |
| 3b | admission | Admission into C04388 Master of Medical Biotechnology (Extension) |
| 3c | admission | Admission into SMJ08075 Engineering Management Sub-major MBA |
| 3d | admission | Admission into MAJ08991 36cp Technology Management Major MBA |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 48080 Introduction to Innovation |
| 2 | unknown | 48081 Innovation Processes |

**Verdict:** permitted / not permitted. Reason:

## 29. S1000049-32931

Student S1000049 asks to enrol in **32931**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32931

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32146 (6cp, 2024-AUT), 42891 (6cp, 2024-SPR), 43011 (6cp, 2025-AUT)
- Currently enrolled: 32516
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(((1 OR 1a OR 1b)) OR (2))`
- Anti-requisite rule: `(1)`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 32144 Technology Research Preparation |
| 2 | admission | Admission into C09019 Bachelor of Information Technology (Honours) Other requisite Faculty Approval FEIT |
| 1a | academic | 42670 Research Foundations (corequisite) |
| 1b | academic | 41079 Computing Science Studio 2 |

Anti-requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | unknown | 32572 Reflective Practice in Information Technology |

**Verdict:** permitted / not permitted. Reason:

## 30. S1000045-32113

Student S1000045 asks to enrol in **32113**.
Published rule: https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode=32113

**Record**

- Course: C04296; major: MAJ02093; sub-major: none
- Admitted to: C04296; Master's Coursework courses owned by FEIT; Master's Coursework owned by FEIT; Master's Coursework course owned by FEIT; Master's Coursework Degree owned by FEIT
- Completed: 32027 (6cp, 2024-AUT), 42037 (6cp, 2024-SPR), 42097 (2cp, 2025-AUT), 42144 (2cp, 2025-SPR), 42893 (2cp, 2024-AUT), 49202 (6cp, 2024-SPR), 95563 (6cp, 2025-AUT)
- Currently enrolled: 42899
- Credit-point cap per session: 24

**Rule as collected**

- Requisite rule: `(((1 OR 1a OR 1b OR 1c) AND (2 OR 2a OR 2b OR 2c OR 2d OR 2e OR 2f OR 2g OR 2h OR 2i OR 2j OR 2k)) OR ((3 OR 3a)))`

Requisite items:

| Item | Type | Text |
|---|---|---|
| 1 | academic | 31271 Database Fundamentals |
| 2 | admission | Admission into Master's Coursework courses owned by FEIT |
| 3 | admission | Admission into C04296 Master of Information Technology (Extension) |
| 1a | academic | 31061 Database Principles |
| 1b | academic | 32606 Database |
| 1c | academic | 94692 Data Science Practice |
| 2a | admission | Admission into Master's Combined Coursework courses owned by FEIT |
| 2b | admission | Admission into Master's Combined Coursework courses co-owned by FEIT |
| 2c | admission | Admission into Grad Dip Extending Previous Area of Study owned by FEIT |
| 2d | admission | Admission into Grad Dip New Area of Study owned by FEIT |
| 2e | admission | Admission into Graduate Certificate courses owned by FEIT |
| 2f | admission | Admission into Master's Coursework owned by TD School. |
| 2g | admission | Admission into Grad Dip Extending Previous Area of Study owned by TD School. |
| 2h | admission | Admission into Grad Dip New Area of Study owned by TD School. |
| 2i | admission | Admission into Graduate Certificate owned by TD School. |
| 2j | admission | Admission into MAJ02902 36cp Information Technology Major MBA |
| 2k | admission | Admission into SMJ02038 Information Technology Sub-major MBA |
| 3a | admission | Admission into C04370 Executive Master of Data Science and Innovation |

**Verdict:** permitted / not permitted. Reason:
