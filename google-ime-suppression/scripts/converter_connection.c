// Copyright 2010-2021, Google Inc.
// All rights reserved.
//
// Redistribution and use in source and binary forms, with or without
// modification, are permitted provided that the following conditions are
// met:
//
//     * Redistributions of source code must retain the above copyright
// notice, this list of conditions and the following disclaimer.
//     * Redistributions in binary form must reproduce the above
// copyright notice, this list of conditions and the following disclaimer
// in the documentation and/or other materials provided with the
// distribution.
//     * Neither the name of Google Inc. nor the names of its
// contributors may be used to endorse or promote products derived from
// this software without specific prior written permission.
//
// THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
// "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
// LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
// A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
// OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
// SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
// LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
// DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
// THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
// (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE

// Protocol reference: https://github.com/google/mozc/blob/master/src/ipc/mach_ipc.cc

#include <mach/mach.h>
#include <servers/bootstrap.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
  mach_msg_header_t header;
  mach_msg_body_t body;
  mach_msg_ool_descriptor_t data;
  mach_msg_type_number_t count;
} Request;

typedef struct {
  Request message;
  mach_msg_max_trailer_t trailer;
} Response;

int convert_request(void *bytes, size_t size, void **result, size_t *result_size) {
  mach_port_t server = MACH_PORT_NULL;
  mach_port_t reply = MACH_PORT_NULL;
  kern_return_t code = bootstrap_look_up(
      bootstrap_port, "com.google.inputmethod.Japanese.Converter.session", &server);
  if (code != KERN_SUCCESS) return code;
  code = mach_port_allocate(mach_task_self(), MACH_PORT_RIGHT_RECEIVE, &reply);
  if (code != KERN_SUCCESS) goto release_server;

  Request request = {0};
  request.header.msgh_bits = MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, MACH_MSG_TYPE_MAKE_SEND) |
                             MACH_MSGH_BITS_COMPLEX;
  request.header.msgh_size = sizeof(request);
  request.header.msgh_remote_port = server;
  request.header.msgh_local_port = reply;
  request.header.msgh_id = 3;
  request.body.msgh_descriptor_count = 1;
  request.data.address = bytes;
  request.data.size = size;
  request.data.copy = MACH_MSG_VIRTUAL_COPY;
  request.data.type = MACH_MSG_OOL_DESCRIPTOR;
  request.count = size;
  code = mach_msg(&request.header, MACH_SEND_MSG | MACH_SEND_TIMEOUT,
                  sizeof(request), 0, MACH_PORT_NULL, 2500, MACH_PORT_NULL);
  if (code != MACH_MSG_SUCCESS) goto release_reply;

  Response response = {0};
  code = mach_msg(&response.message.header, MACH_RCV_MSG | MACH_RCV_TIMEOUT,
                  0, sizeof(response), reply, 2500, MACH_PORT_NULL);
  if (code != MACH_MSG_SUCCESS) goto release_reply;
  if (response.message.header.msgh_id != 3 ||
      response.message.body.msgh_descriptor_count != 1 ||
      response.message.data.type != MACH_MSG_OOL_DESCRIPTOR) {
    mach_msg_destroy(&response.message.header);
    code = -1;
    goto release_reply;
  }
  size_t length = response.message.data.size;
  *result = malloc(length ? length : 1);
  if (*result == NULL) {
    code = -2;
  } else {
    if (length) memcpy(*result, response.message.data.address, length);
    *result_size = length;
  }
  mach_msg_destroy(&response.message.header);

release_reply:
  mach_port_mod_refs(mach_task_self(), reply, MACH_PORT_RIGHT_RECEIVE, -1);
release_server:
  mach_port_deallocate(mach_task_self(), server);
  return code;
}
