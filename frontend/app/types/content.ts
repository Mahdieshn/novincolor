// Static page text comes from the API (GET /api/pages/<slug>/), edited by staff in the admin panel.
export interface PageSection {
  heading: string
  paragraphs: string[]
  items: string[]
}

export interface StaticPage {
  slug: string
  title: string
  intro: string
  seo_title: string
  description: string
  sections: PageSection[]
}

export interface PhoneLink {
  display: string
  href: string
}

export interface ContactInfo {
  phone: PhoneLink
  mobile: PhoneLink
  email: string
  address: string
  social: { label: string, href: string, handle: string }[]
}
