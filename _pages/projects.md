---
layout: page
title: projects
permalink: /projects/
description:
nav: true
nav_order: 2
---

My research follows two lines. The first, on historical visual news culture, I have built up step by step since my PhD. The second, on colonial visual sources and deforestation, is newer and forms the basis for my next project.

<div class="project-list">
  {%- assign sorted_projects = site.projects | sort: "importance" -%}
  {%- for project in sorted_projects %}
  <div><a href="{{ project.url | relative_url }}">{{ project.title }}</a> <span class="project-desc">— {{ project.description }}</span></div>
  {%- endfor %}
</div>
