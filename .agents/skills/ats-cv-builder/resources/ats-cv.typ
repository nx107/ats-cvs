// ATS-Pure Single-Column CV Template (Typst 0.13+)
// Zero tables, zero headers/footers, disabled ligatures, linear reading order, EN LTR & AR RTL.

#let data = if "data_json" in sys.inputs {
  json(bytes(sys.inputs.at("data_json")))
} else {
  json(sys.inputs.at("data", default: "../examples/sample-cv-ai-track.json"))
}

#let meta = data.at("meta", default: (:))
#let contact = data.at("contact", default: (:))

#let lang = meta.at("language", default: "en")
#let is-ar = lang == "ar"
#let dir-mode = if meta.at("direction", default: if is-ar { "rtl" } else { "ltr" }) == "rtl" { rtl } else { ltr }
#let paper-size = if meta.at("page_size", default: "a4") == "letter" { "us-letter" } else { "a4" }
#let margin-mm = meta.at("margin_mm", default: 15.0) * 1mm
#let base-size = meta.at("font_size_pt", default: 10.2) * 1pt
#let line-lead = if is-ar { 0.68em } else { (meta.at("line_spacing", default: 1.14) - 0.50) * 1em }
#let font-choice = meta.at("font_family", default: if is-ar { "Arial" } else { "Arial" })
#let list-sep = if is-ar { "، " } else { ", " }

// Layout-only spacing scale (never content). Tuned automatically by build_pdf.py to balance page fill.
#let sp = meta.at("spacing_scale", default: 1.0)
// Floor for every structural gap() (title->subline, subline->body, entry->entry, heading): the clear
// whitespace never drops below this, whatever meta.spacing_scale is, so tightening a layout can
// never glue the employer line onto its title. The overlap is the descender + ascender of adjacent
// lines that eats into a raw gap (the same constants build_docx.py uses).
#let min-clear = 3.0pt
// overlap-em was measured at the floor with the recommended fonts, taking the worst pair and size:
// 0.34em (Georgia 9.5pt, title -> employer line) in Latin text, and 0.44em in Arabic, where the
// diacritic marks of a bullet rise above the letters. 0.06em is left as spare.
#let overlap-em = if is-ar { 0.50 } else { 0.40 }
#let min-raw = min-clear + overlap-em * base-size
#let gap(x) = v(calc.max(x * sp * base-size, min-raw))
// Entries are clearly separated: the gap before an entry after the first never drops below
// min-raw + 0.40em, so a title is never glued to the previous entry's last line (technologies,
// last bullet or sub-line). Header lines stay slightly more open than body gaps:
// min-raw + 0.15em. build_docx.py holds the same two floors (ENTRY_EXTRA_EM, HEAD_EXTRA_EM).
#let gap-entry(x) = v(calc.max(x * sp * base-size, min-raw + 0.40 * base-size))
#let gap-head(x) = v(calc.max(x * sp * base-size, min-raw + 0.15 * base-size))
// List rows and skill groups are never tighter than nominal bullets (0.42em).
#let gap-small(x) = v(calc.max(x * sp * base-size, 0.42 * base-size))
#let present-word = if is-ar { "حتى الآن" } else { "Present" }
#let progress-word = if is-ar { "قيد التنفيذ" } else { "In progress" }

#let default-titles-en = (
  summary: "PROFESSIONAL SUMMARY",
  experience: "PROFESSIONAL EXPERIENCE",
  internships: "INTERNSHIPS & PRACTICAL EXPERIENCE",
  projects: "PROJECTS",
  skills: "TECHNICAL SKILLS",
  education: "EDUCATION",
  certifications: "CERTIFICATIONS",
  courses: "COURSES & WORKSHOPS",
  languages: "LANGUAGES",
  volunteer: "VOLUNTEER EXPERIENCE",
  awards: "AWARDS & ACHIEVEMENTS",
  publications: "PUBLICATIONS",
  memberships: "PROFESSIONAL MEMBERSHIPS",
)

#let default-titles-ar = (
  summary: "الملخص المهني",
  experience: "الخبرات العملية",
  internships: "التدريب العملي والسريري",
  projects: "المشاريع",
  skills: "المهارات",
  education: "التعليم",
  certifications: "الشهادات المهنية",
  courses: "الدورات التدريبية",
  languages: "اللغات",
  volunteer: "العمل التطوعي",
  awards: "الجوائز والإنجازات",
  publications: "الأبحاث والمنشورات",
  memberships: "العضويات المهنية",
)

#let default-titles = if is-ar { default-titles-ar } else { default-titles-en }
#let custom-titles = meta.at("section_titles", default: (:))

#let section-title(key) = {
  custom-titles.at(key, default: default-titles.at(key, default: upper(key)))
}

#let tech-label = if is-ar { "التقنيات: " } else { "Technologies: " }
#let course-label = if is-ar { "المقررات ذات الصلة: " } else { "Relevant Coursework: " }
#let cred-label = if is-ar { "رقم الشهادة: " } else { "Credential ID: " }

#set document(
  title: contact.at("full_name", default: "CV") + if meta.at("target_role", default: "") != "" { " – " + meta.at("target_role") } else { "" },
  author: contact.at("full_name", default: ""),
)

#set page(
  paper: paper-size,
  margin: (top: margin-mm, bottom: margin-mm, left: margin-mm, right: margin-mm),
  fill: white,
)

#set text(
  font: font-choice,
  size: base-size,
  fill: rgb("#111111"),
  lang: lang,
  dir: dir-mode,
  ligatures: is-ar,
)

#set align(if is-ar { right } else { left })

#set par(
  leading: line-lead,
  spacing: if is-ar { 0.62em } else { 0.55em },
  justify: false,
)

#set list(
  marker: [•],
  indent: 0.35em,
  body-indent: 0.5em,
  spacing: calc.max((if is-ar { 0.5em } else { 0.42em }) * sp, 0.34em),  // bullets never touch
)

// All vertical rhythm comes from explicit gap() tokens, so no block adds hidden spacing.
#set block(above: 0pt, below: 0pt)

#show link: it => text(fill: rgb("#111111"), it)

// Spacing tokens (em, scaled by meta.spacing_scale). The SAME tokens drive every block:
//   title->subline 0.7 · subline->body 0.85 · entry->entry 1.0 · heading above 1.35 / below 0.75
//   header: name->headline 0.5em of the 20pt name (min 9pt) · headline->contact 0.85 · contact->contact 0.6
#let t-title-sub = 0.7
#let t-sub-body = 0.85
#let t-entry = 1.0
#let t-list-item = 0.55
#let t-contact = 0.6
#let name-size = 20pt
// Spacing under a line is eaten by that line's own descender box (~0.25em), so the gap under the
// large name is sized from the name, not from the body font: at least 10.5pt raw (~5pt clear).
#let name-gap = calc.max(10.5pt, 0.5 * name-size * sp)

// Secondary type sizes. Each is capped at the body size, so a small body (9.5 pt) never shows a
// date or employer line larger than its own text. They are whole half-points because that is the
// smallest step Word can store, so the DOCX shows exactly the sizes this PDF does (build_docx.py
// holds the same values).
#let heading-size = calc.max(11.0pt, base-size)   // headline and section headings
#let sub-size = calc.min(10.0pt, base-size)       // employer / institution line
#let small-size = calc.min(9.5pt, base-size)      // dates, contact lines, technologies, URLs, detail lines
#let date-size = small-size

// Section Heading (Single-column paragraph + thin bottom rule; zero tables)
#let render-heading(title) = {
  gap(1.35)
  block(
    width: 100%,
    stroke: (bottom: 0.75pt + rgb("#333333")),
    inset: (bottom: 3.5pt),
    text(size: heading-size, weight: "bold", tracking: if is-ar { 0pt } else { 0.35pt }, title),
  )
  gap(0.75)
}

// Any entry with a start but no end is ongoing: "Start – Present". No dates at all -> nothing.
#let date-range(start-d, end-d) = {
  if start-d != "" and end-d != "" {
    start-d + " – " + end-d
  } else if start-d != "" {
    start-d + " – " + present-word
  } else {
    end-d
  }
}

// Entry header: the bold title line with its right-aligned date (isolated boxes prevent RTL BiDi
// mixing), then the secondary line under it: employer, institution or project URL.
// RULE: every gap introduces the element AFTER it. An entry that ends with its secondary line
// therefore leaves no trailing space before the next entry or the next section heading.
#let entry-head(left-content, right-content, sub) = {
  if right-content != "" {
    block(width: 100%)[#box[#left-content] #h(1fr) #box[#right-content]]
  } else {
    block(width: 100%)[#left-content]
  }
  if sub != none {
    gap(t-title-sub)
    block(width: 100%)[#sub]
  }
}

// Gap from an entry header to the lines under it: from the secondary line when there is one,
// otherwise straight from the title.
#let body-gap(sub) = gap(if sub != none { t-sub-body } else { t-title-sub })

// Internships and placements: known start -> "Start – Present"; no dates at all -> "In progress".
// Never counts elapsed time (no "six months completed").
#let ongoing-range(start-d, end-d) = {
  let d = date-range(start-d, end-d)
  if d != "" { d } else { progress-word }
}

// ================= CONTACT BLOCK (IN DOCUMENT BODY) =================
#let full-name = contact.at("full_name", default: "")
#let headline = contact.at("headline", default: "")
#let location = contact.at("location", default: "")
#let work-auth = contact.at("work_authorization", default: "")
#let phone = contact.at("phone", default: "")
#let email = contact.at("email", default: "")
#let links = contact.at("links", default: ())

// Each line of the header carries the gap that introduces it, so the header never leaves a
// trailing gap before the first section heading.
#let line1-items = ()
#if location != "" { line1-items.push([#location]) }
#if work-auth != "" { line1-items.push([#work-auth]) }
#if phone != "" { line1-items.push([#box(text(dir: ltr, phone))]) }
#if email != "" { line1-items.push([#box(link("mailto:" + email)[#text(dir: ltr, email)])]) }

#block(width: 100%)[
  #text(size: name-size, weight: "bold", if is-ar { full-name } else { upper(full-name) })
]
#if headline != "" [
  #v(name-gap)
  #block(width: 100%)[
    #text(size: heading-size, weight: "semibold", fill: rgb("#222222"), headline)
  ]
]

#if line1-items.len() > 0 [
  #if headline != "" { gap-head(t-sub-body) } else { v(name-gap) }
  #block(width: 100%)[
    #text(size: date-size, line1-items.join([ | ]))
  ]
]

#let line2-items = ()
#for item in links {
  let lbl = item.at("label", default: item.at("url", default: ""))
  let u = item.at("url", default: "")
  if lbl != "" {
    if u != "" {
      line2-items.push([#box(link(u)[#text(dir: ltr, lbl)])])
    } else {
      line2-items.push([#box(text(dir: ltr, lbl))])
    }
  }
}

#if line2-items.len() > 0 [
  #gap-head(t-contact)
  #block(width: 100%)[
    #text(size: date-size, line2-items.join([ | ]))
  ]
]

// ================= SECTION RENDERERS =================

#let render-summary() = {
  let s = data.at("summary", default: "")
  if s != "" {
    render-heading(section-title("summary"))
    par(s)
  }
}

#let render-experience() = {
  let items = data.at("experience", default: ())
  if items.len() > 0 {
    render-heading(section-title("experience"))
    for (idx, role) in items.enumerate() {
      if idx > 0 { gap-entry(t-entry) }
      let comp = role.at("company", default: "")
      let loc = role.at("location", default: "")
      let sub-text = if loc != "" { comp + " – " + loc } else { comp }
      let sub = if sub-text != "" { text(style: if is-ar { "normal" } else { "italic" }, size: sub-size, sub-text) }
      entry-head(
        text(weight: "bold", role.at("title", default: "")),
        text(size: date-size, date-range(role.at("start_date", default: ""), role.at("end_date", default: ""))),
        sub,
      )
      let bullets = role.at("bullets", default: ())
      if bullets.len() > 0 {
        body-gap(sub)
        for b in bullets {
          list.item(b)
        }
      }
    }
  }
}

#let render-internships() = {
  let items = data.at("internships", default: ())
  if items.len() > 0 {
    render-heading(section-title("internships"))
    for (idx, item) in items.enumerate() {
      if idx > 0 { gap-entry(t-entry) }
      let org = item.at("organization", default: "")
      let dept = item.at("department", default: "")
      let loc = item.at("location", default: "")
      let hrs = item.at("hours", default: "")
      let sub-parts = ()
      if org != "" { sub-parts.push(if dept != "" { org + " (" + dept + ")" } else { org }) }
      if loc != "" { sub-parts.push(loc) }
      if hrs != "" { sub-parts.push(hrs) }
      let sub = if sub-parts.len() > 0 { text(style: if is-ar { "normal" } else { "italic" }, size: sub-size, sub-parts.join(" – ")) }
      entry-head(
        text(weight: "bold", item.at("title", default: "")),
        text(size: date-size, ongoing-range(item.at("start_date", default: ""), item.at("end_date", default: ""))),
        sub,
      )
      let bullets = item.at("bullets", default: ())
      if bullets.len() > 0 {
        body-gap(sub)
        for b in bullets {
          list.item(b)
        }
      }
    }
  }
}

#let render-projects() = {
  let items = data.at("projects", default: ())
  if items.len() > 0 {
    render-heading(section-title("projects"))
    for (idx, proj) in items.enumerate() {
      if idx > 0 { gap-entry(t-entry) }
      let title-part = [
        #text(weight: "bold", proj.at("name", default: ""))
        #if proj.at("role", default: "") != "" [ – #text(style: if is-ar { "normal" } else { "italic" }, proj.at("role")) ]
      ]
      let u = proj.at("url", default: "")
      let ulbl = proj.at("url_label", default: u)
      let sub = if ulbl != "" { text(size: small-size, if u != "" { box(link(u)[#text(dir: ltr, ulbl)]) } else { box(text(dir: ltr, ulbl)) }) }
      entry-head(title-part, text(size: date-size, date-range(proj.at("start_date", default: ""), proj.at("end_date", default: ""))), sub)
      let bullets = proj.at("bullets", default: ())
      if bullets.len() > 0 {
        body-gap(sub)
        for b in bullets {
          list.item(b)
        }
      }
      let techs = proj.at("technologies", default: ())
      if techs.len() > 0 {
        gap-small(0.3)
        block(width: 100%)[
          #text(size: date-size)[#text(weight: "bold", tech-label)#techs.join(list-sep)]
        ]
      }
    }
  }
}

#let render-skills() = {
  let groups = data.at("skills", default: ())
  if groups.len() > 0 {
    render-heading(section-title("skills"))
    let shown = 0
    for g in groups {
      let cat = g.at("category", default: "")
      let items = g.at("items", default: ())
      if items.len() > 0 {
        if shown > 0 { gap-small(0.45) }
        block(width: 100%)[
          #if cat != "" [#text(weight: "bold", cat + ": ") ]#items.join(list-sep)
        ]
        shown += 1
      }
    }
  }
}

#let render-education() = {
  let items = data.at("education", default: ())
  if items.len() > 0 {
    render-heading(section-title("education"))
    for (idx, edu) in items.enumerate() {
      if idx > 0 { gap-entry(t-entry) }
      let inst = edu.at("institution", default: "")
      let loc = edu.at("location", default: "")
      let line2 = if loc != "" { inst + " – " + loc } else { inst }
      let sub = if line2 != "" { text(size: sub-size, line2) }
      entry-head(
        text(weight: "bold", edu.at("degree", default: "")),
        text(size: date-size, edu.at("graduation_date", default: "")),
        sub,
      )
      let extras = ()
      if edu.at("gpa", default: "") != "" { extras.push("GPA: " + edu.at("gpa")) }
      if edu.at("honors", default: "") != "" { extras.push(edu.at("honors")) }
      if extras.len() > 0 {
        body-gap(sub)
        block(width: 100%)[#text(size: date-size, extras.join(" | "))]
      }
      let courses = edu.at("coursework", default: ())
      if courses.len() > 0 {
        if extras.len() > 0 { gap(t-sub-body) } else { body-gap(sub) }
        block(width: 100%)[
          #text(size: date-size)[#text(weight: "bold", course-label)#courses.join(", ")]
        ]
      }
    }
  }
}

// Simple list sections (certifications, courses, awards, publications, memberships) render every
// entry as a REGULAR-WEIGHT bulleted line: no bold item names, no date-aligned rows.
// Rows are separated by a LEADING gap-small(t-list-item) before every row after the first and
// before a row's detail line; a list never trails into the next heading.
#let list-item(left-content, right-content) = {
  if right-content != "" {
    block(width: 100%)[#h(0.35em)•#h(0.5em)#box[#left-content] #h(1fr) #box[#right-content]]
  } else {
    list.item(left-content)
  }
}

#let render-certifications() = {
  let items = data.at("certifications", default: ())
  if items.len() > 0 {
    render-heading(section-title("certifications"))
    for (idx, cert) in items.enumerate() {
      let left = [
        #cert.at("name", default: "")
        #if cert.at("issuer", default: "") != "" [ – #cert.at("issuer") ]
      ]
      let right = cert.at("date", default: "")
      if cert.at("expiry", default: "") != "" {
        right = if right != "" { right + " (Exp. " + cert.at("expiry") + ")" } else { "Exp. " + cert.at("expiry") }
      }
      if idx > 0 { gap-small(t-list-item) }
      list-item(left, text(size: date-size, right))
      let meta-parts = ()
      if cert.at("credential_id", default: "") != "" {
        meta-parts.push([#cred-label#cert.at("credential_id")])
      }
      let u = cert.at("url", default: "")
      let ulbl = cert.at("url_label", default: u)
      if ulbl != "" {
        meta-parts.push(if u != "" { [#link(u)[#text(dir: ltr, ulbl)]] } else { [#text(dir: ltr, ulbl)] })
      }
      if meta-parts.len() > 0 {
        gap-small(t-list-item)
        block(width: 100%)[#h(0.85em)#text(size: small-size, meta-parts.join([ | ]))]
      }
    }
  }
}

#let render-courses() = {
  let items = data.at("courses", default: ())
  if items.len() > 0 {
    render-heading(section-title("courses"))
    for (idx, c) in items.enumerate() {
      let left = [
        #c.at("name", default: "")
        #if c.at("provider", default: "") != "" [ – #c.at("provider") ]
        #if c.at("duration", default: "") != "" [ (#c.at("duration")) ]
      ]
      let u = c.at("url", default: "")
      let ulbl = c.at("url_label", default: u)
      if idx > 0 { gap-small(t-list-item) }
      list-item(left, text(size: date-size, c.at("date", default: "")))
      if ulbl != "" {
        gap-small(t-list-item)
        block(width: 100%)[
          #h(0.85em)#text(size: small-size, if u != "" { link(u)[#text(dir: ltr, ulbl)] } else { text(dir: ltr, ulbl) })
        ]
      }
    }
  }
}

#let render-languages() = {
  let items = data.at("languages", default: ())
  if items.len() > 0 {
    render-heading(section-title("languages"))
    let parts = ()
    for item in items {
      let entry = text(weight: "bold", item.at("language", default: "")) + " – " + item.at("proficiency", default: "")
      if item.at("test_score", default: "") != "" {
        entry = entry + " (" + item.at("test_score") + ")"
      }
      parts.push(entry)
    }
    block(width: 100%)[#parts.join([  |  ])]
  }
}

#let render-volunteer() = {
  let items = data.at("volunteer", default: ())
  if items.len() > 0 {
    render-heading(section-title("volunteer"))
    for (idx, v-item) in items.enumerate() {
      if idx > 0 { gap-entry(t-entry) }
      let d = date-range(v-item.at("start_date", default: ""), v-item.at("end_date", default: ""))
      entry-head(
        [#text(weight: "bold", v-item.at("role", default: "")) – #v-item.at("organization", default: "")],
        text(size: date-size, d),
        none,
      )
      let bullets = v-item.at("bullets", default: ())
      if bullets.len() > 0 {
        body-gap(none)
        for b in bullets {
          list.item(b)
        }
      }
    }
  }
}

#let render-awards() = {
  let items = data.at("awards", default: ())
  if items.len() > 0 {
    render-heading(section-title("awards"))
    for (idx, a) in items.enumerate() {
      let left = [
        #a.at("title", default: "")
        #if a.at("issuer", default: "") != "" [ – #a.at("issuer") ]
      ]
      if idx > 0 { gap-small(t-list-item) }
      list-item(left, text(size: date-size, a.at("date", default: "")))
      if a.at("description", default: "") != "" {
        gap-small(t-list-item)
        block(width: 100%)[#h(0.85em)#text(size: small-size, a.at("description"))]
      }
    }
  }
}

#let render-publications() = {
  let items = data.at("publications", default: ())
  if items.len() > 0 {
    render-heading(section-title("publications"))
    for (idx, p) in items.enumerate() {
      if idx > 0 { gap-small(t-list-item) }
      list-item(p.at("title", default: ""), text(size: date-size, p.at("date", default: "")))
      let details = ()
      if p.at("authors", default: "") != "" { details.push([#p.at("authors")]) }
      if p.at("venue", default: "") != "" { details.push([#text(style: if is-ar { "normal" } else { "italic" }, p.at("venue"))]) }
      let u = p.at("url", default: "")
      let ulbl = p.at("url_label", default: u)
      if ulbl != "" {
        details.push(if u != "" { [#link(u)[#text(dir: ltr, ulbl)]] } else { [#text(dir: ltr, ulbl)] })
      }
      if details.len() > 0 {
        gap-small(t-list-item)
        block(width: 100%)[#h(0.85em)#text(size: small-size, details.join([ | ]))]
      }
    }
  }
}

#let render-memberships() = {
  let items = data.at("memberships", default: ())
  if items.len() > 0 {
    render-heading(section-title("memberships"))
    for (idx, m) in items.enumerate() {
      let d = date-range(m.at("start_date", default: ""), m.at("end_date", default: ""))
      let left = [
        #m.at("organization", default: "")
        #if m.at("role", default: "") != "" [ – #m.at("role") ]
      ]
      if idx > 0 { gap-small(t-list-item) }
      list-item(left, text(size: date-size, d))
    }
  }
}

#let default-order = (
  "summary",
  "experience",
  "internships",
  "projects",
  "skills",
  "education",
  "certifications",
  "courses",
  "languages",
  "volunteer",
  "awards",
  "publications",
  "memberships",
)

#let order = meta.at("section_order", default: default-order)

#for sec in order {
  if sec == "summary" { render-summary() }
  else if sec == "experience" { render-experience() }
  else if sec == "internships" { render-internships() }
  else if sec == "projects" { render-projects() }
  else if sec == "skills" { render-skills() }
  else if sec == "education" { render-education() }
  else if sec == "certifications" { render-certifications() }
  else if sec == "courses" { render-courses() }
  else if sec == "languages" { render-languages() }
  else if sec == "volunteer" { render-volunteer() }
  else if sec == "awards" { render-awards() }
  else if sec == "publications" { render-publications() }
  else if sec == "memberships" { render-memberships() }
}
