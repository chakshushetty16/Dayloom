# Dayloom

> **Turn scattered photos into meaningful memories and beautifully
> personal designs.**

Dayloom is a personal memory and creative-design platform that helps
people do more with the photographs and videos they already have.
Instead of leaving moments buried in a camera roll, Dayloom helps users
understand, organize, revisit, and creatively present them.

The product combines two connected but independently useful experiences:

1.  **My Journal** --- transform photos, videos, notes, and optional
    voice memos into editable stories across days, weeks, months, and
    trips.
2.  **Template Studio** --- create beautiful, editable visual designs
    from personal photos, using ready-made templates or AI-generated
    layouts shaped around the user's media and its context.

Dayloom is built around a simple belief: **a photograph preserves what a
moment looked like; a memory helps preserve what that moment meant.**

------------------------------------------------------------------------

## Table of Contents

-   [The Problem](#the-problem)
-   [Our Vision](#our-vision)
-   [The Dayloom Experience](#the-dayloom-experience)
    -   [My Journal](#1-my-journal)
    -   [Template Studio](#2-template-studio)
-   [AI-Powered Personalization](#ai-powered-personalization)
-   [A Google Drive-First Storage
    Approach](#a-google-drive-first-storage-approach)
-   [How Dayloom Works](#how-dayloom-works)
-   [Product Principles](#product-principles)
-   [High-Level Technical Direction](#high-level-technical-direction)
-   [Core Data Concepts](#core-data-concepts)
-   [Privacy, Trust, and User Control](#privacy-trust-and-user-control)
-   [Potential Roadmap](#potential-roadmap)
-   [The Long-Term Opportunity](#the-long-term-opportunity)

------------------------------------------------------------------------

## The Problem

People capture hundreds or thousands of photographs and videos: trips,
birthdays, everyday routines, family gatherings, friendships, college
life, celebrations, and small moments that matter.

But most of that media ends up scattered across galleries and cloud
folders.

-   Important moments become difficult to find.
-   A camera roll shows photographs, but rarely the story connecting
    them.
-   Dates and locations can provide context, but they cannot explain
    what a moment felt like.
-   Creating a photo journal, scrapbook, collage, or shareable post
    manually takes time and design effort.
-   Existing templates often force very different sets of photographs
    into the same fixed layouts.
-   People may remember that an event mattered without remembering every
    detail surrounding it.

The opportunity is not simply to build another photo-storage
application. It is to create a product that helps people turn their
existing media into something they can understand, edit, revisit, and
share.

## Our Vision

Dayloom aims to become a personal memory space where photographs are the
starting point for stories and creative expression.

A user should be able to upload a collection of photos and videos, let
Dayloom organize the available context, add their own thoughts when they
want to, and receive a meaningful starting point that they remain free
to change.

The result should feel personal rather than generic.

Dayloom should not pretend to know things that a photograph cannot
reveal. It should distinguish between:

-   **Observable information:** what appears in an image or video.
-   **Available metadata:** timestamps, location information, and other
    file metadata when present.
-   **User-provided context:** notes, voice memos, answers, names,
    feelings, and personal recollections.
-   **AI-generated suggestions:** possible themes, summaries, captions,
    layouts, or questions that the user can accept, edit, or reject.

The user's own recollection remains the authority on what the moment
meant.

------------------------------------------------------------------------

## The Dayloom Experience

Dayloom has two major product surfaces. They can share media, context,
and AI capabilities, but neither should depend on the other to be
useful.

### 1. My Journal

**My Journal turns a collection of media into an editable personal
memory story.**

Users can create memories at different levels:

-   **Day:** A story about a particular day.
-   **Week:** A collection of moments and activities from a week.
-   **Month:** A broader reflection on the month's experiences.
-   **Trip:** A connected narrative for a journey, holiday, or visit.

A journal story is more than a block of generated text followed by a
photo gallery. Photographs should be placed meaningfully throughout the
story, so the media and narrative work together.

#### Journal experience

1.  The user uploads photos and videos.
2.  Dayloom reads available metadata and analyzes the media.
3.  Related items can be grouped into moments using signals such as
    time, location, and visual similarity.
4.  Dayloom prepares a draft story from the available evidence.
5.  When useful, Dayloom asks the user short questions to collect
    context that cannot be reliably inferred.
6.  The user edits the narrative, changes photo placement, adds notes,
    or skips suggestions.
7.  The finished story is saved in the user's private memory space.

#### Context-aware questions

Dayloom can ask questions that help make a story more personal.

Examples:

-   What was the highlight of this day?
-   Who were you with?
-   Was there a moment you especially want to remember?
-   What made this place memorable?
-   Is there anything about this day that the photos do not show?

Questions should be relevant to the uploaded material, not a repetitive
questionnaire. Users must be able to skip them.

Dayloom should also support honest, neutral prompts. Not every day is
exciting or happy, and the product should never force positivity or
invent emotional meaning.

### 2. Template Studio

**Template Studio turns personal photographs into beautiful, editable
visual designs.**

It is an independent creative tool. A user should be able to open
Template Studio and make something even if they have never created a
journal story.

Possible outputs include:

-   Photo collages
-   Travel posters
-   Magazine-style layouts
-   Scrapbook pages
-   Photo cards
-   Birthday and celebration designs
-   Instagram posts and stories
-   Multi-page visual journals
-   Travel and year-in-review designs

Template Studio should support two complementary creation paths.

#### A. Ready-made templates

Dayloom provides a curated library of professionally designed templates.

Users can browse, preview, select a template, choose their photographs,
and personalize the result. The system should intelligently fit the
selected photographs into the template while preserving the template's
design intent.

Template categories could include travel, family, friends, celebrations,
everyday moments, college memories, and minimal photo journals.

#### B. AI-generated designs

Users can also ask Dayloom to create a design specifically for their
photographs.

The AI considers available signals such as:

-   What is visually present in the photographs.
-   The number and orientation of the selected images.
-   Available timestamps and location metadata.
-   User notes, voice memos, or answers.
-   The user's selected purpose or preferred format, if provided.
-   The overall theme suggested by the collection.

For example:

  -----------------------------------------------------------------------
  Photo collection                    Possible creative direction
  ----------------------------------- -----------------------------------
  Beach, sunset, and coastal          Coastal editorial or travel
  photographs                         postcard

  Mountains and hiking photographs    Adventure journal or expedition
                                      poster

  Birthday gathering                  Celebration collage or photo card

  Old family photographs              Nostalgic scrapbook

  College events and friends          Modern yearbook or memory poster

  Food and city photographs           Urban travel magazine
  -----------------------------------------------------------------------

These are suggestions, not fixed rules. The user should be able to
choose another direction.

#### Designs should be editable, not flat images

A key product requirement is that an AI-generated design should not
simply be a flattened image that the user cannot change.

The AI should produce a structured design description containing
elements such as:

-   Canvas dimensions and background.
-   Text blocks and typography.
-   Image placements and crop settings.
-   Shapes, decorations, and graphic elements.
-   Colours, spacing, alignment, and layering.
-   The relationship between elements.

Dayloom's design editor can then render those elements as independently
editable objects.

The user should be able to:

-   Replace or reposition photographs.
-   Edit text and captions.
-   Change fonts and colours.
-   Move, resize, or remove elements.
-   Adjust the layout.
-   Ask AI to regenerate or refine the design.
-   Export the finished result.

#### Multiple creative directions

The same set of photographs could produce several different design
concepts. For example, one travel collection might become:

1.  A clean editorial magazine page.
2.  A nostalgic scrapbook.
3.  A bold travel poster.

The user chooses the direction they like and continues editing it.

The goal is not to generate random decoration. It is to create coherent
designs that respond to the actual photographs and the user's intended
output.

------------------------------------------------------------------------

## AI-Powered Personalization

AI is a core capability of Dayloom, but it should work as a careful
assistant rather than an unquestioned source of truth.

Different AI tasks should have clear responsibilities.

### Photo understanding

Analyze images to identify visible subjects, scenes, objects,
activities, and useful visual characteristics. The system may also
generate embeddings or other representations to help find related
images.

### Metadata and context extraction

Read available metadata such as timestamps and GPS coordinates when
present. Metadata may be missing, inaccurate, or stripped from a file,
so Dayloom should never assume it exists.

### Moment grouping

Group related media into possible moments using multiple signals:

-   Time proximity.
-   Location proximity, when available.
-   Visual similarity.
-   User-selected grouping.
-   Additional context supplied by the user.

The user should be able to correct groupings.

### Story generation

Create an editable story draft using verified media observations,
available metadata, and user-provided context. The system should avoid
unsupported claims about people, relationships, emotions, or events.

### Question generation

Identify gaps where a short user answer would materially improve the
story. Questions should be contextual, optional, and limited to what is
useful.

### Design generation

Produce a structured, editable design specification based on the media,
theme, intended output, and user preferences. The renderer---not the
language model alone---should enforce layout constraints and produce the
final visual result.

### Captions and writing assistance

Suggest captions, titles, short descriptions, and alternative wording
based on the selected media and story context. Suggestions should remain
editable.

------------------------------------------------------------------------

## A Google Drive-First Storage Approach

Dayloom is exploring a storage model in which users keep their original
photos and videos in their own Google Drive.

The intended experience is:

1.  The user signs in to Dayloom with Google.
2.  Dayloom separately requests the required Google Drive authorization.
3.  With the user's permission, Dayloom creates a dedicated `Dayloom`
    folder in their Drive.
4.  Original uploaded media is stored in that folder.
5.  Dayloom keeps the references and application-specific information
    needed to organize and process the media.
6.  The backend accesses the media when it needs to perform an
    authorized operation.

A possible folder organization is:

``` text
My Drive/
└── Dayloom/
    ├── Photos/
    ├── Videos/
    ├── Generated Memories/
    └── Exports/
```

The exact folder structure can evolve as the product develops.

### Why this approach matters

-   Original media can remain in the user's own Drive.
-   Dayloom does not need to make its own permanent media bucket the
    primary home for every original upload.
-   Users can retain ownership and control of their files in a familiar
    storage service.
-   The architecture can reduce the amount of original media that
    Dayloom needs to retain itself.

### Important implementation considerations

Google sign-in and Google Drive authorization are separate. A successful
login does not automatically authorize Drive access.

The application must request only the permissions it needs, handle
expired or revoked authorization, respect Drive storage limits, and
explain how media is accessed and processed.

Google Drive storage does not mean that media is never processed by
Dayloom. Images may need to be read by the backend or sent to an AI
provider for analysis. Temporary processing copies, thumbnails, caches,
and generated outputs must have clearly defined storage and deletion
policies.

Dayloom should also maintain the minimum application data needed to
function, such as Drive file IDs, ownership associations, metadata,
story content, and design specifications.

**This is a proposed product direction, not a claim that the Drive
integration is already implemented or finalized.** OAuth scopes,
verification requirements, folder behavior, and the exact storage policy
must be validated before launch.

------------------------------------------------------------------------

## How Dayloom Works

The following flows describe the intended product behavior at a high
level.

### Journal pipeline

``` text
User signs in
    |
    v
User authorizes Google Drive
    |
    v
User uploads photos and videos
    |
    v
Store original media in user's Drive
    |
    v
Read available metadata and process media
    |
    v
Group related items into moments
    |
    v
Understand available context
    |
    v
Ask optional questions when context is missing
    |
    v
Generate an editable story draft
    |
    v
User reviews and edits the story
    |
    v
Save to the user's Dayloom journal
```

### Template Studio pipeline

``` text
User opens Template Studio
    |
    v
Select photos or a media collection
    |
    v
Choose a ready-made template OR request an AI design
    |
    v
Understand media and identify the design theme
    |
    v
Create or populate a structured design
    |
    v
Render the design in an editable canvas
    |
    v
User adjusts text, photos, colours, and layout
    |
    v
Export and share
```

The two pipelines can share media processing, metadata, image
understanding, and user context. They should still remain independently
usable.

------------------------------------------------------------------------

## Product Principles

These principles should guide product decisions and implementation.

### 1. Personal, not generic

The output should respond to the user's actual photographs and context.
A collection of beach photographs should not receive the same treatment
as a family celebration.

### 2. Honest, not invented

Dayloom must distinguish between what it can observe and what it does
not know. It should ask rather than invent personal details or feelings.

### 3. Editable by default

Stories and designs are drafts that users can control. AI should
accelerate creation, not remove user agency.

### 4. Useful without AI

Users should still be able to browse, organize, edit, and use ready-made
templates without relying on AI generation for every action.

### 5. Two independent experiences

My Journal and Template Studio should share useful infrastructure
without forcing users into one particular workflow.

### 6. Privacy and transparency

Users should understand where their media lives, when it is accessed,
whether it is processed by an AI provider, and how to disconnect or
delete their data.

### 7. Quality over unnecessary automation

Dayloom should not generate a story, ask a question, or add a decorative
element simply because it can. Every generated element should improve
the user's experience.

------------------------------------------------------------------------

## High-Level Technical Direction

The architecture should support a web-first product with clear
boundaries between media management, AI workflows, story editing, design
generation, and rendering.

The following is a proposed starting direction. Individual technologies
should be validated against the team's experience, project scope,
operational cost, and implementation needs.

  -----------------------------------------------------------------------
  Area                    Possible technology /   Responsibility
                          approach                
  ----------------------- ----------------------- -----------------------
  Web application         Next.js, React,         Main user experience
                          TypeScript              and application routes

  UI styling              Tailwind CSS            Consistent interface
                                                  and responsive layouts

  Authentication          Auth.js or another      Google sign-in and
                          OAuth solution          session management

  Cloud media             Google Drive API        User-authorized media
                                                  storage and retrieval

  Database                PostgreSQL              Users, media
                                                  references, metadata,
                                                  stories, designs

  Vector search           pgvector, if needed     Similarity search and
                                                  related-media retrieval

  Background jobs         BullMQ with Redis, or   Media processing and
                          Inngest                 longer-running AI
                                                  workflows

  Journal editor          TipTap or a comparable  Editable memory stories
                          rich-text editor        

  Design editor           Konva.js or Fabric.js   Interactive,
                                                  object-based design
                                                  canvas

  AI layer                Vision-capable model    Image understanding,
                          and LLM                 questions, stories,
                                                  design specifications

  Rendering               Playwright or Satori,   Exporting designs and
                          depending on output     stories

  Temporary processing    Controlled temporary    Short-lived files
                          storage                 needed during
                                                  processing
  -----------------------------------------------------------------------

### Suggested backend responsibilities

The backend can begin as a modular application rather than being split
into many microservices. The important part is keeping responsibilities
clear.

-   **Authentication and User Module:** Accounts, sessions, Google
    authorization, and user settings.
-   **Drive and Media Module:** Folder creation, uploads, file
    references, downloads, and media lifecycle.
-   **Media Processing Module:** Metadata extraction, thumbnails, format
    handling, and image preparation.
-   **Moment and Context Module:** Related-media grouping and context
    assembly.
-   **Journal Module:** Questions, story generation, editing, and
    saving.
-   **Template Module:** Template catalog, template configuration, and
    slot population.
-   **AI Design Module:** Theme analysis and structured editable design
    generation.
-   **Rendering and Export Module:** Canvas rendering and downloadable
    outputs.

Start with a maintainable modular architecture. Separate services or
workers can be introduced when workload and operational needs justify
them.

------------------------------------------------------------------------

## Core Data Concepts

These are conceptual entities, not a finalized database schema.

  -----------------------------------------------------------------------
  Concept                             What it represents
  ----------------------------------- -----------------------------------
  User                                A Dayloom account and its
                                      preferences

  Drive Connection                    The user's authorized connection to
                                      Google Drive

  Asset                               A photo or video, including its
                                      Drive reference

  Asset Metadata                      Available timestamps, location,
                                      dimensions, and processing
                                      information

  Moment                              A group of related assets

  User Context                        Notes, voice memos, answers, and
                                      user-provided details

  Story                               A day, week, month, or trip memory

  Story Block                         An editable section of a story,
                                      potentially containing text or
                                      media

  Template                            A reusable, structured design

  Design                              A generated or customized
                                      composition

  Design Element                      An editable image, text, shape, or
                                      other canvas object

  Render                              An exported image, PDF, or other
                                      output

  Usage / Subscription                Usage limits and paid-plan
                                      information, if monetization is
                                      introduced
  -----------------------------------------------------------------------

A critical design consideration is to keep original media references
separate from generated stories and designs. A user should be able to
edit or regenerate a story without losing the original photographs.

------------------------------------------------------------------------

## Privacy, Trust, and User Control

Dayloom may handle deeply personal photographs, relationships,
locations, and recollections. Privacy cannot be treated as a later
enhancement.

The product should be designed with the following expectations:

-   Request only the Google permissions necessary for the feature being
    used.
-   Explain clearly why Drive access is required.
-   Keep user data isolated between accounts.
-   Never expose one user's media or generated content to another user
    without explicit sharing.
-   Define how temporary processing files are handled and deleted.
-   Explain which AI providers receive media or derived information.
-   Avoid sending unnecessary personal information to AI services.
-   Provide a way to disconnect Google Drive.
-   Provide clear deletion behavior for Dayloom data and files created
    in the user's Drive.
-   Make it clear that deleting a Dayloom record and deleting a Drive
    file may be separate actions.

The product's privacy promises must match the actual implementation and
the terms of its service providers.

------------------------------------------------------------------------

## Potential Roadmap

The roadmap should be adapted to the team's capacity. The first goal is
to validate a complete, usable experience---not to build every long-term
feature at once.

### Phase 1 --- Foundation

-   Set up the web application and backend structure.
-   Implement Google sign-in.
-   Validate Google Drive authorization and folder creation.
-   Upload and retrieve media from the user's Drive.
-   Store user and media references in PostgreSQL.
-   Build basic media processing and metadata extraction.
-   Establish account isolation and basic deletion behavior.

### Phase 2 --- First Journal Experience

-   Group uploaded media into moments.
-   Generate a basic day story.
-   Add contextual questions.
-   Build the editable journal experience.
-   Save and revisit stories.
-   Add basic privacy and processing controls.

### Phase 3 --- Template Studio

-   Build the template catalog.
-   Implement a structured template representation.
-   Create the editable design canvas.
-   Support photo replacement and text editing.
-   Add basic image and PDF export.
-   Introduce several polished ready-made templates.

### Phase 4 --- AI-Powered Design Generation

-   Analyze a selected photo collection.
-   Detect possible themes and creative directions.
-   Generate structured design specifications.
-   Render generated designs as editable objects.
-   Offer multiple design variations.
-   Add layout validation and regeneration controls.

### Phase 5 --- Broader Memory Experience

-   Week, month, and trip stories.
-   Better media search and retrieval.
-   Voice memos and richer user context.
-   Captions and design recommendations.
-   Shareable outputs and additional export formats.
-   Explore printed memory books and other extensions.

------------------------------------------------------------------------

## The Long-Term Opportunity

Dayloom can grow beyond a tool that organizes photographs.

It can become a place where users return to understand their past
experiences, create something meaningful from their media, and preserve
memories in formats they enjoy.

The Journal experience helps users remember and reflect.

The Template Studio helps users create and share.

The shared foundation---personal media, context, AI understanding, and
editable outputs---makes both experiences stronger.

**Dayloom is not about generating more content. It is about helping
people make more meaning from the moments they have already captured.**

------------------------------------------------------------------------

## Project Status

This README describes the product vision and proposed direction. It is
not a statement that the features or architecture are already
implemented.

Technical choices, Google Drive permissions, data retention policies, AI
providers, pricing, and release scope should be validated during
implementation.
