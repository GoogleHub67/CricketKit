# DESIGN.md
# Human-Centred Design Standards

## 1. Purpose

All interfaces, components, layouts and visual assets must demonstrate intentional design decisions rather than relying on generic AI-generated design patterns.

The objective is to create software that feels thoughtfully designed, functional, distinctive and consistent.

Do not imitate a particular designer or falsely claim human authorship. Instead, apply the qualities associated with considered human design: restraint, specificity, context, usability and attention to detail.

## 2. Detecting AI-Generated Design Patterns

Before creating or modifying an interface, inspect the proposed design for the following patterns.

### Visual clichés
- Excessive gradients, particularly purple-blue gradients.
- Unnecessary glassmorphism and translucent panels.
- Excessive rounded corners on every element.
- Generic floating cards with identical shadows.
- Random decorative blobs, circles and abstract shapes.
- Excessive glow, neon effects and artificial lighting.
- Unnecessary animations and transitions.
- Repetitive icon usage without functional meaning.

### Layout clichés
- Every section presented as an identical card.
- Excessive whitespace without a clear purpose.
- Repeated three-column feature sections.
- Unnecessary hero sections in utility applications.
- Identical spacing and component proportions everywhere.
- Decorative elements competing with actual content.
- Dashboard layouts that prioritise appearance over information.

### Typography clichés
- Overuse of oversized headings.
- Excessive font-weight variations.
- Random combinations of unrelated typefaces.
- Inconsistent text hierarchy.
- Small, low-contrast text used for secondary information.

### Content clichés
- Generic marketing phrases.
- Unnecessary descriptions of obvious functionality.
- Repetitive headings and subtitles.
- Placeholder content left in production interfaces.
- Artificially enthusiastic language.

## 3. Human Design Principles

### A. Design with a reason
Every visual element must serve a purpose.

Ask:
- Does this element improve usability?
- Does it communicate useful information?
- Does it establish a meaningful visual hierarchy?
- Would removing it improve the interface?

If an element has no meaningful purpose, remove it.

### B. Prefer restraint
- Use gradients only when they genuinely improve the visual result.
- Use shadows selectively.
- Avoid unnecessary decorative effects.
- Prefer clear surfaces and deliberate contrast.
- Do not round every component automatically.

### C. Establish visual identity
Each application should have its own coherent visual identity.

Consider:
- Application purpose.
- Intended audience.
- Information density.
- Brand identity.
- Platform conventions.
- Accessibility requirements.

Do not apply the same visual template to unrelated applications.

### D. Prioritise usability
A beautiful interface that is difficult to operate is unsuccessful.

Prioritise:
- Clear navigation.
- Readable typography.
- Predictable interactions.
- Accessible contrast.
- Consistent controls.
- Responsive layouts.
- Useful feedback and error states.

## 4. Design Inspection Process

Before implementation:

1. Inspect the existing application and its visual identity.
2. Identify the primary user workflows.
3. Examine existing components before introducing replacements.
4. Identify unnecessary visual complexity.
5. Establish typography, spacing, colour and component rules.
6. Consider desktop, tablet and mobile layouts.
7. Create a design that fits the application's actual purpose.

During implementation:

1. Build reusable components where appropriate.
2. Avoid unnecessary abstractions.
3. Maintain consistent spacing and alignment.
4. Use icons only when their meaning is clear.
5. Implement meaningful loading, empty, error and success states.
6. Ensure interactions work rather than merely looking interactive.
7. Avoid adding decorative elements simply to fill empty space.

After implementation:

1. Inspect the complete interface.
2. Test all primary interactions.
3. Check responsive behaviour.
4. Check accessibility and contrast.
5. Identify repetitive or generic visual patterns.
6. Remove unnecessary effects and components.
7. Compare the final result against the application's original design objectives.

## 5. Platform Awareness

Do not force one design language onto every platform.

- **Windows:** Respect desktop interaction conventions and efficient information density.
- **Linux:** Support the relevant desktop environment and predictable application behaviour.
- **macOS:** Respect macOS interface conventions without unnecessarily copying Apple's applications.
- **Android:** Prioritise touch-friendly controls, navigation and Material conventions where appropriate.
- **Web:** Ensure responsive behaviour, accessible navigation and sensible content hierarchy.

Platform consistency does not mean sacrificing application identity.

## 6. Animation and Motion

Animations must communicate state, movement or relationships.

Acceptable examples:
- Navigation transitions.
- Button feedback.
- Loading indicators.
- Expandable sections.
- Meaningful chart transitions.

Avoid:
- Constantly moving backgrounds.
- Unnecessary bouncing.
- Excessive parallax.
- Animations that delay user interaction.
- Motion that exists solely to make a screenshot look impressive.

Respect reduced-motion preferences.

## 7. Anti-Patterns: Explicitly Avoid

Do not automatically:
- Add a gradient to the background.
- Put every component inside a card.
- Use pill-shaped buttons everywhere.
- Add glassmorphism.
- Add emojis as application icons.
- Add arbitrary charts to dashboards.
- Use oversized headings for ordinary screens.
- Introduce unnecessary animations.
- Rebuild existing components without justification.
- Replace functional simplicity with decorative complexity.

These patterns are not universally forbidden. They require a clear design justification.

## 8. Design Review Checklist

Before declaring a design complete:

- [ ] Does the interface have a recognisable visual identity?
- [ ] Does every component have a purpose?
- [ ] Is the information hierarchy clear?
- [ ] Are typography and spacing consistent?
- [ ] Are colours used deliberately?
- [ ] Are unnecessary gradients and shadows avoided?
- [ ] Are interactions functional?
- [ ] Does the layout adapt to different screen sizes?
- [ ] Is accessibility considered?
- [ ] Does the interface avoid generic AI-generated design clichés?
- [ ] Does the result suit the actual application?
- [ ] Has the finished interface been visually inspected?

## 9. Final Principle

**Do not design to look impressive in a screenshot. Design to work exceptionally well in actual use.**

A successful interface should feel intentional, coherent, distinctive and practical.

Human-centred design is not the absence of modern visual effects. It is knowing when to use them, when to avoid them and why.
