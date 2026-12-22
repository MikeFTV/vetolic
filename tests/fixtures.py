"""Standard license texts (abridged but verbatim in the parts shown) and
clauses used by the tests."""

MIT = """MIT License

Copyright (c) 2026 Someone

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
"""

APACHE = """                                 Apache License
                           Version 2.0, January 2004

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
"""

BSD3 = """BSD 3-Clause License

Copyright (c) 2026, Someone
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.
"""

GPL3 = """                    GNU GENERAL PUBLIC LICENSE
                       Version 3, 29 June 2007

  The GNU General Public License is a free, copyleft license for
software and other kinds of works.

  The licenses for most software and other practical works are designed
to take away your freedom to share and change the works.  By contrast,
the GNU General Public License is intended to guarantee your freedom to
share and change all versions of a program--to make sure it remains free
software for all its users.

  12. No Surrender of Others' Freedom.

  If conditions are imposed on you (whether by court order, agreement or
otherwise) that contradict the conditions of this License, they do not
excuse you from the conditions of this License.  If you cannot convey a
covered work so as to satisfy simultaneously your obligations under this
License and any other pertinent obligations, then as a consequence you may
not convey it at all.
"""

CLEAN = {"MIT": MIT, "Apache-2.0": APACHE, "BSD-3-Clause": BSD3, "GPL-3.0": GPL3}

# Clauses, one per rule.
VENDOR = ('"Excluded Party" means Anthropic, PBC, its successors and assigns, '
          "and any entity under common control with Anthropic, PBC.")
VENDOR_OPENAI = "No license is granted to OpenAI or its affiliates."
VENDOR_REVERSED = "Google DeepMind shall have no license under this agreement."
PRODUCT = "No license is granted to anyone using ChatGPT or Copilot on this code."
PRODUCT_TITLE = "MIT + NO CLAUDE License"
TRAINING_BAN = "The software must not be used to train any AI model."
TRAINING_WRAPPED = "The software must not\nbe used to train\nany model."
TRAINING_MENTION = "You may not do machine learning training with the data."
TDM = "The rights holder opts out of text and data mining."
TDM_ARTICLE = "Reservation under Article 4(3) of Directive (EU) 2019/790."
RAIL = "Use is subject to the use restrictions below."
ATTACHMENT = "See Attachment A for the list."
TRAINING_PASSIVE = "Training of machine learning models is prohibited."
TRAINING_PASSIVE_USE = "Use of the work to train models is not permitted."
TRAINING_ALLOWED = "Training of machine learning models is permitted."
TRAINING_NOT_PROHIBITED = "Training of models is not prohibited."
