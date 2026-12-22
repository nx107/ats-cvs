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
  spacing: if is-ar { 0.42em } else { 0.34em },
)

#show link: it => text(fill: rgb("#111111"), it)

// Section Heading (Single-column paragraph + thin bottom rule; zero tables)
#let render-heading(title) = {
  v(1.15em)
  block(
    width: 100%,
    below: 0.65em,
    stroke: (bottom: 0.75pt + rgb("#333333")),
    inset: (bottom: 3.5pt),
    text(size: 11.2pt, weight: "bold", tracking: if is-ar { 0pt } else { 0.35pt }, title),
  )
}

// Single-line Start/End Header (Zero tables; isolated boxes prevent RTL BiDi mixing)
#let split-line(left-content, right-content) = {
  if right-content != "" {
    block(width: 100%, below: if is-ar { 0.42em } else { 0.34em })[#box[#left-content] #h(1fr) #box[#right-content]]
  } else {
    block(width: 100%, below: if is-ar { 0.42em } else { 0.34em })[#left-content]
  }
}

#let date-range(start-d, end-d) = {
  if start-d != "" and end-d != "" {
    start-d + " – " + end-d
  } else if start-d != "" {
    start-d
  } else {
    end-d
  }
}

// ================= CONTACT BLOCK (IN DOCUMENT BODY) =================
#let full-name = contact.at("full_name", default: "")
#let headline = contact.at("headline", default: "")
#let location = contact.at("location", default: "")
#let work-auth = contact.at("work_authorization", default: "")
#let phone = contact.at("phone", default: "")
#let email = contact.at("email", default: "")
#let links = contact.at("links", default: ())

#block(width: 100%, below: 0.9em)[
  #text(size: 20pt, weight: "bold", if is-ar { full-name } else { upper(full-name) })
]

#if headline != "" [
  #block(width: 100%, below: 0.8em)[
    #text(size: 11.2pt, weight: "semibold", fill: rgb("#222222"), headline)
  ]
]

#let line1-items = ()
#if location != "" { line1-items.push([#location]) }
#if work-auth != "" { line1-items.push([#work-auth]) }
#if phone != "" { line1-items.push([#box(text(dir: ltr, phone))]) }
#if email != "" { line1-items.push([#box(link("mailto:" + email)[#text(dir: ltr, email)])]) }

#if line1-items.len() > 0 [
  #block(width: 100%, below: if links.len() > 0 { 0.34em } else { 0.65em })[
    #text(size: 9.6pt, line1-items.join([ | ]))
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
  #block(width: 100%, below: 0.65em)[
    #text(size: 9.6pt, line2-items.join([ | ]))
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
      if idx > 0 { v(0.65em) }
      let d = date-range(role.at("start_date", default: ""), role.at("end_date", default: ""))
      split-line(
        text(weight: "bold", role.at("title", default: "")),
        text(size: 9.6pt, d),
      )
      let comp = role.at("company", default: "")
      let loc = role.at("location", default: "")
      let sub = if loc != "" { comp + " – " + loc } else { comp }
      if sub != "" {
        block(width: 100%, below: if is-ar { 0.42em } else { 0.34em })[#text(style: if is-ar { "normal" } else { "italic" }, size: 9.8pt, sub)]
      }
      for b in role.at("bullets", default: ()) {
        list.item(b)
      }
    }
  }
}

#let render-internships() = {
  let items = data.at("internships", default: ())
  if items.len() > 0 {
    render-heading(section-title("internships"))
    for (idx, item) in items.enumerate() {
      if idx > 0 { v(0.65em) }
      let d = date-range(item.at("start_date", default: ""), item.at("end_date", default: ""))
      split-line(
        text(weight: "bold", item.at("title", default: "")),
        text(size: 9.6pt, d),
      )
      let org = item.at("organization", default: "")
      let dept = item.at("department", default: "")
      let loc = item.at("location", default: "")
      let hrs = item.at("hours", default: "")
      let sub-parts = ()
      if org != "" { sub-parts.push(if dept != "" { org + " (" + dept + ")" } else { org }) }
      if loc != "" { sub-parts.push(loc) }
      if hrs != "" { sub-parts.push(hrs) }
      if sub-parts.len() > 0 {
        block(width: 100%, below: if is-ar { 0.42em } else { 0.34em })[#text(style: if is-ar { "normal" } else { "italic" }, size: 9.8pt, sub-parts.join(" – "))]
      }
      for b in item.at("bullets", default: ()) {
        list.item(b)
      }
    }
  }
}

#let render-projects() = {
  let items = data.at("projects", default: ())
  if items.len() > 0 {
    render-heading(section-title("projects"))
    for (idx, proj) in items.enumerate() {
      if idx > 0 { v(0.55em) }
      let d = date-range(proj.at("start_date", default: ""), proj.at("end_date", default: ""))
      let title-part = [
        #text(weight: "bold", proj.at("name", default: ""))
        #if proj.at("role", default: "") != "" [ – #text(style: if is-ar { "normal" } else { "italic" }, proj.at("role")) ]
      ]
      split-line(title-part, text(size: 9.6pt, d))
      let u = proj.at("url", default: "")
      let ulbl = proj.at("url_label", default: u)
      if ulbl != "" {
        block(width: 100%, below: 0.32em)[
          #text(size: 9.4pt, if u != "" { box(link(u)[#text(dir: ltr, ulbl)]) } else { box(text(dir: ltr, ulbl)) })
        ]
      }
      for b in proj.at("bullets", default: ()) {
        list.item(b)
      }
      let techs = proj.at("technologies", default: ())
      if techs.len() > 0 {
        block(width: 100%, above: 0.35em, below: 0.2em)[
          #text(size: 9.6pt)[#text(weight: "bold", tech-label)#techs.join(list-sep)]
        ]
      }
    }
  }
}

#let render-skills() = {
  let groups = data.at("skills", default: ())
  if groups.len() > 0 {
    render-heading(section-title("skills"))
    for g in groups {
      let cat = g.at("category", default: "")
      let items = g.at("items", default: ())
      if items.len() > 0 {
        block(width: 100%, below: if is-ar { 0.42em } else { 0.34em })[
          #if cat != "" [#text(weight: "bold", cat + ": ") ]#items.join(list-sep)
        ]
      }
    }
  }
}

#let render-education() = {
  let items = data.at("education", default: ())
  if items.len() > 0 {
    render-heading(section-title("education"))
    for (idx, edu) in items.enumerate() {
      if idx > 0 { v(0.7em) }
      split-line(
        text(weight: "bold", edu.at("degree", default: "")),
        text(size: 9.6pt, edu.at("graduation_date", default: "")),
      )
      let inst = edu.at("institution", default: "")
      let loc = edu.at("location", default: "")
      let line2 = if loc != "" { inst + " – " + loc } else { inst }
      block(width: 100%, below: if is-ar { 0.5em } else { 0.45em })[#text(size: 9.8pt, line2)]
      let extras = ()
      if edu.at("gpa", default: "") != "" { extras.push("GPA: " + edu.at("gpa")) }
      if edu.at("honors", default: "") != "" { extras.push(edu.at("honors")) }
      if extras.len() > 0 {
        block(width: 100%, below: 0.3em)[#text(size: 9.6pt, extras.join(" | "))]
      }
      let courses = edu.at("coursework", default: ())
      if courses.len() > 0 {
        block(width: 100%, below: 0.16em)[
          #text(size: 9.6pt)[#text(weight: "bold", course-label)#courses.join(", ")]
        ]
      }
    }
  }
}

#let render-certifications() = {
  let items = data.at("certifications", default: ())
  if items.len() > 0 {
    render-heading(section-title("certifications"))
    for cert in items {
      let left = [
        #text(weight: "bold", cert.at("name", default: ""))
        #if cert.at("issuer", default: "") != "" [ – #cert.at("issuer") ]
      ]
      let right = cert.at("date", default: "")
      if cert.at("expiry", default: "") != "" {
        right = right + " (Exp. " + cert.at("expiry") + ")"
      }
      split-line(left, text(size: 9.6pt, right))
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
        block(width: 100%, below: 0.32em)[#text(size: 9.3pt, meta-parts.join([ | ]))]
      }
    }
  }
}

#let render-courses() = {
  let items = data.at("courses", default: ())
  if items.len() > 0 {
    render-heading(section-title("courses"))
    // Regular-weight bulleted entries with generous line spacing; date right-aligned only when present.
    set list(spacing: 0.8em)
    for c in items {
      let left = [
        #c.at("name", default: "")
        #if c.at("provider", default: "") != "" [ – #c.at("provider") ]
        #if c.at("duration", default: "") != "" [ (#c.at("duration")) ]
      ]
      let d = c.at("date", default: "")
      let u = c.at("url", default: "")
      let ulbl = c.at("url_label", default: u)
      if d != "" {
        block(width: 100%, below: 0.8em)[#h(0.35em)•#h(0.5em)#box[#left] #h(1fr) #box[#text(size: 9.6pt, d)]]
      } else {
        list.item(left)
      }
      if ulbl != "" {
        block(width: 100%, below: 0.5em)[
          #h(1.1em)#text(size: 9.3pt, if u != "" { link(u)[#text(dir: ltr, ulbl)] } else { text(dir: ltr, ulbl) })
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
    block(width: 100%, below: 0.15em)[#parts.join([  |  ])]
  }
}

#let render-volunteer() = {
  let items = data.at("volunteer", default: ())
  if items.len() > 0 {
    render-heading(section-title("volunteer"))
    for (idx, v-item) in items.enumerate() {
      if idx > 0 { v(0.35em) }
      let d = date-range(v-item.at("start_date", default: ""), v-item.at("end_date", default: ""))
      split-line(
        [#text(weight: "bold", v-item.at("role", default: "")) – #v-item.at("organization", default: "")],
        text(size: 9.6pt, d),
      )
      for b in v-item.at("bullets", default: ()) {
        list.item(b)
      }
    }
  }
}

#let render-awards() = {
  let items = data.at("awards", default: ())
  if items.len() > 0 {
    render-heading(section-title("awards"))
    for a in items {
      let left = [
        #text(weight: "bold", a.at("title", default: ""))
        #if a.at("issuer", default: "") != "" [ – #a.at("issuer") ]
      ]
      split-line(left, text(size: 9.6pt, a.at("date", default: "")))
      if a.at("description", default: "") != "" {
        block(width: 100%, below: 0.2em)[#text(size: 9.6pt, a.at("description"))]
      }
    }
  }
}

#let render-publications() = {
  let items = data.at("publications", default: ())
  if items.len() > 0 {
    render-heading(section-title("publications"))
    for p in items {
      let left = [#text(weight: "bold", p.at("title", default: ""))]
      split-line(left, text(size: 9.6pt, p.at("date", default: "")))
      let details = ()
      if p.at("authors", default: "") != "" { details.push([#p.at("authors")]) }
      if p.at("venue", default: "") != "" { details.push([#text(style: if is-ar { "normal" } else { "italic" }, p.at("venue"))]) }
      let u = p.at("url", default: "")
      let ulbl = p.at("url_label", default: u)
      if ulbl != "" {
        details.push(if u != "" { [#link(u)[#text(dir: ltr, ulbl)]] } else { [#text(dir: ltr, ulbl)] })
      }
      if details.len() > 0 {
        block(width: 100%, below: 0.22em)[#text(size: 9.5pt, details.join([ | ]))]
      }
    }
  }
}

#let render-memberships() = {
  let items = data.at("memberships", default: ())
  if items.len() > 0 {
    render-heading(section-title("memberships"))
    for m in items {
      let d = date-range(m.at("start_date", default: ""), m.at("end_date", default: ""))
      let left = [
        #text(weight: "bold", m.at("organization", default: ""))
        #if m.at("role", default: "") != "" [ – #m.at("role") ]
      ]
      split-line(left, text(size: 9.6pt, d))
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
