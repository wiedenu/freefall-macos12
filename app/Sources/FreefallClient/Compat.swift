import SwiftUI

// macOS 12 (Monterey) compatibility shims. Each one uses the native API on
// macOS 13+ and a plain fallback on macOS 12, so newer Macs look unchanged.

/// `LabeledContent` is macOS 13+. On 12 it is a label, a spacer and the content.
public struct CompatLabeledContent<Content: View>: View {
    let title: String
    let content: Content
    public init(_ title: String, @ViewBuilder content: () -> Content) {
        self.title = title
        self.content = content()
    }
    public var body: some View {
        if #available(macOS 13, *) {
            LabeledContent(title) { content }
        } else {
            HStack {
                Text(title)
                Spacer(minLength: 8)
                content
            }
        }
    }
}

/// `NavigationSplitView` is macOS 13+. On 12 it is a sidebar `NavigationView`.
public struct CompatSplitView<Sidebar: View, Detail: View>: View {
    let sidebarWidth: CGFloat
    let sidebar: Sidebar
    let detail: Detail
    public init(sidebarWidth: CGFloat, @ViewBuilder sidebar: () -> Sidebar, @ViewBuilder detail: () -> Detail) {
        self.sidebarWidth = sidebarWidth
        self.sidebar = sidebar()
        self.detail = detail()
    }
    public var body: some View {
        if #available(macOS 13, *) {
            NavigationSplitView {
                sidebar.navigationSplitViewColumnWidth(sidebarWidth)
            } detail: {
                detail
            }
        } else {
            // macOS 12: a plain sidebar and detail side by side. NavigationView
            // sizes the detail pane from its content, which overflowed the window.
            HStack(spacing: 0) {
                sidebar.listStyle(.sidebar).frame(width: sidebarWidth)
                Divider()
                detail.frame(maxWidth: .infinity, maxHeight: .infinity)
            }
        }
    }
}

/// `Form` with the grouped look is macOS 13+. On 12 the default Form lays rows out
/// in two centred columns and overflows a narrow window, so use an inset list.
public struct CompatForm<Content: View>: View {
    let content: Content
    public init(@ViewBuilder content: () -> Content) { self.content = content() }
    public var body: some View {
        if #available(macOS 13, *) {
            Form { content }
        } else {
            List { content }.listStyle(.inset)
        }
    }
}

extension View {
    /// `.formStyle(.grouped)` is macOS 13+; on 12 the form keeps its default look.
    @ViewBuilder public func compatGroupedForm() -> some View {
        if #available(macOS 13, *) { self.formStyle(.grouped) } else { self }
    }

    /// `.contentTransition(.interpolate)` is macOS 13+; on 12 there is no transition.
    @ViewBuilder public func compatInterpolateTransition() -> some View {
        if #available(macOS 13, *) { self.contentTransition(.interpolate) } else { self }
    }

    /// Text tracking is macOS 13+; kerning is the macOS 12 equivalent.
    public func compatTracking(_ value: CGFloat) -> some View {
        self.modifier(CompatTracking(value: value))
    }
}

struct CompatTracking: ViewModifier {
    let value: CGFloat
    func body(content: Content) -> some View {
        if #available(macOS 13, *) { content.tracking(value) } else { content }
    }
}

/// `ViewThatFits` is macOS 13+. On 12 the content always sits in a scroll view.
public struct CompatFitOrScroll<Content: View>: View {
    let content: Content
    public init(@ViewBuilder content: () -> Content) { self.content = content() }
    public var body: some View {
        if #available(macOS 13, *) {
            ViewThatFits(in: .vertical) {
                content
                ScrollView(.vertical) { content }
            }
        } else {
            ScrollView(.vertical) { content }
        }
    }
}
