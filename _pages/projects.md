---
layout: page
title: projects
permalink: /projects/
description: My research follows two lines. The first, on historical visual news culture, I have built up step by step since my PhD. The second, on colonial visual sources and deforestation, is newer and forms the basis for my next project.
nav: true
nav_order: 2
---

<div class="projects">
  {%- assign sorted_projects = site.projects | sort: "importance" -%}
  <div class="grid">
    {%- for project in sorted_projects -%}
      {% include projects.html %}
    {%- endfor %}
  </div>
</div>
