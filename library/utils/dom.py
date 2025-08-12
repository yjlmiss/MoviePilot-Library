from xml.dom import minidom


class DomUtils:
    @staticmethod
    def add_node(doc: minidom.Document, parent, tag: str, text: str = None):
        node = doc.createElement(tag)
        if isinstance(parent, minidom.Document):
            parent.appendChild(node)
        else:
            parent.appendChild(node)
        if text is not None:
            node.appendChild(doc.createTextNode(str(text)))
        return node

