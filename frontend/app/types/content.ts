// Static page content lives in app/content/*.ts as plain data, so the owner can edit the
// wording without touching templates.
export interface ContentSection {
  heading?: string
  paragraphs?: string[]
  items?: string[]
}

export interface FaqItem {
  question: string
  answer: string
}
