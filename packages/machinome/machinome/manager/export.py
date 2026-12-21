# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

import argparse
import sys
import logging
from machinome import viewer as viewers
from machinome.core.loader import ProjectManifestError, load_node, select_model
from machinome.core.app import widgetless_refusal
from machinome.core.export import (
    ExportAppRefused, ExportLayerRefused, ExportModelPathError,
    WidgetBundleMissing, embedder, export_node,
)
from machinome.manifest import reference_origin


logger = logging.getLogger('manager.export')


class Export:
    """Exports a node as a static embeddable artifact: manifest.json
    plus the STL meshes, ready to be served by any static file host."""

    needs_node = True

    def add_arguments(self, parser):
        parser.add_argument(
            '-o', '--output',
            type=str,
            default='export',
            help='Output directory (default: export)',
        )
        # Removed options, kept only to be refused naming what to write.
        parser.add_argument('--fps', default=None, help=argparse.SUPPRESS)
        parser.add_argument('--frames', default=None,
                            help=argparse.SUPPRESS)
        parser.add_argument(
            '--viewer',
            metavar='NAME',
            default=None,
            help='The viewer whose files the export embeds (default: the '
                 f"project's viewer, else {viewers.DEFAULTS['embed']})",
        )
        parser.add_argument(
            '--layer',
            metavar='KEY',
            default=None,
            help='Export only the parts on the layer the model declares '
                 'under KEY, the whole machine\'s behaviour kept (default: '
                 'the whole model)',
        )
        parser.add_argument(
            '--no-widget',
            dest='widget',
            action='store_false',
            help='Export only manifest and models, without the '
                 'embeddable viewer (index.html + machinome-viewer.js)',
        )

    def handle(self, args):
        for option in ('fps', 'frames'):
            if getattr(args, option, None) is not None:
                from machinome.simulation.refusals import export_pacing

                sys.stderr.write(f'Error: {export_pacing("--" + option)}\n')
                sys.exit(1)
        # The viewer whose files the export embeds, chosen and asked before
        # anything is loaded or written; `--no-widget` asks none.
        viewer = None
        if args.widget:
            try:
                try:
                    viewer = viewers.resolve(
                        'embed', 'machinome export',
                        getattr(args, 'viewer', None),
                        reference_origin(args.path)).NAME
                except ImportError as absent:
                    raise WidgetBundleMissing(absent) from None
                embedder(viewer)
            except (WidgetBundleMissing, LookupError, RuntimeError,
                    ProjectManifestError) as error:
                sys.stderr.write(f'Error: {error}\n')
                sys.exit(1)

        try:
            selection = select_model(args.path)
            selection.anchor()
            node = load_node(selection.reference,
                             overrides=getattr(args, 'set', None))
        except Exception as e:
            sys.stderr.write(f'Error loading node: {e}\n')
            sys.exit(1)

        # A model's app travels only with the widget: refused before
        # anything is built (OpenSpec change `declare-a-models-app`).
        refusal = None if args.widget else widgetless_refusal(node)
        if refusal is not None:
            sys.stderr.write(f'Error: {refusal}\n')
            sys.exit(1)

        try:
            export_node(node, args.output,
                        widget=args.widget, viewer=viewer,
                        layer=getattr(args, 'layer', None))
        except (ExportAppRefused, ExportLayerRefused, ExportModelPathError,
                WidgetBundleMissing) as error:
            sys.stderr.write(f'Error: {error}\n')
            sys.exit(1)

        print(f'Exported to {args.output}')
